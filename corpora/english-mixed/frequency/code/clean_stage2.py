#!/usr/bin/env python3
"""Stage2: offset-preserving corpus cleaning, proven whole-document rebalance and deterministic block manifests.
Raw texts and rows remain local. Dependency stage1_build.py is the exact published Stage1 selection implementation.
"""
from __future__ import annotations
import argparse,collections,functools,hashlib,html,io,json,os,re,sqlite3,sys
from pathlib import Path
import zstandard as zstd
import stage1_build as s

STAGE1='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a'
SURPLUS='5345a93a818705df3e3f25116cefd74745417edea2455b9686ac41843d5df2ac'
POOL='a2c5cb8f43000dbf829f8b067b27f6391ac6f5bc20427dc8fdbc2ceff70c3755'
FROZEN_REVISIONS={'stage1':'e5feb90e6f6a1e15d421aac66f93e50cb0f8478a','corpus':STAGE1,'receipt_pool':POOL}
URL=re.compile(r"(?i)(?<![\w@])(?:https?://|ftp://|www\.)[^\s<>\[\]{}\"'“”‘’]+")
MAIL=re.compile(r"(?i)(?<![\w@])[\w.+'-]+@[a-z\d][a-z\d.-]*\.[a-z]{2,20}(?![\w@-])")
ENTITY=re.compile(r"&(?:[a-zA-Z0-9]{2,22}|#(?:[0-9]{1,6}|x[0-9a-fA-F]{1,6}));")
HTML=re.compile(r"(?is)</?(?:br|p|div|span|em|i|b|strong|li|ul|ol|table|td|tr|caption|blockquote|del|a|small|sup|sub)(?:\s+[^<>{}]{0,300})?\s*/?>")
CODE=re.compile(r"(?is)<(?:pre|code|script|style)(?:\s+[^<>{}]{0,300})?>.*?</(?:pre|code|script|style)\s*>|(?m:^\s*(```|~~~)[^\n]*\n[^\0]*?^\s*\1\s*$)")
PG_INIT=re.compile(r"(?is)\A\s*(?:\*+\s*)?(?:[A-Za-z0-9 ,.;:'’&()\n]{0,240}\n)?(?:Produced by|Transcribed (?:from|by)|Prepared (?:by|from)|Digitized by|Proofreading Team)\b[^\n]*(?:\n(?!\s*\n)[^\n]+){0,7}(?=\n\s*\n)")
PG_ILL=re.compile(r"(?im)^[ \t]*(?:\[Illustration(?::|\b)|\[Frontispiece:|\[Cover:)[^\]\0]{0,1200}\][ \t]*(?=\n|$)")
PG_PAGE=re.compile(r"(?im)^[ \t]*\[(?:Page\s+)?(?:\d{1,4}|[ivxlcdm]{1,7})\s*\][ \t]*(?=\n|$)")
PG_TOC=re.compile(r"(?im)^[ \t]*(?:table of )?contents[ \t:]*\n")
PG_TOC_ROW=re.compile(r"(?i)^\s*(?:(?:chapter|part|book)\s+)?(?:[IVXLCDM]{1,8}|\d{1,3})[.:]?\s*(?:\.?\s*(?=[A-Z]).{1,115})?\s*\d{0,3}\s*$")
PG_EMPH=re.compile(r"(?<!\w)_(?=\w)|(?<=\w)_(?!\w)")
MEDIA_CREDIT=re.compile(r"(?im)^[ \t]*(?:(?:photo(?:graph)?|image|illustration|featured image|screenshot)(?: source| credit)?\s*[:.]|(?:photo(?:graph)?|image)\s+(?:by|courtesy of)\s+)[^\n]{1,260}$")
CREDIT_COMMONS=re.compile(r"(?i)\b(?:CC(?:[\s-]*(?:BY|SA|NC|ND|0)){1,4}|creative commons|public domain|unsplash|flickr|wikimedia commons|copyright|licensed under|courtesy)\b")
CITATION=re.compile(r"(?i)\[\s*(?:citation needed|clarification needed|verification needed|failed verification|better source needed)\s*\]")
WIKI_FILES=re.compile(r"(?i)\[\[(?:File|Image|Category):[^\n\]]{1,500}\]\]")
ORAL_STAGE=re.compile(r"(?i)(?<![\w])\((?:unintelligible|inaudible|laughter|laughs|laughing|applause|coughs|coughing|sneezes|breathing)\)(?!\w)")
BOT_TRANSLATION=re.compile(r"(?im)^\s*(?:this (?:article|document|post|text|story|page|answer) (?:was|has been|is) (?:entirely )?(?:automatically translated|machine[- ]translated|(?:written|generated) by (?:an? )?(?:AI\b|ChatGPT\b|a large language model))|as an ai language model[,.;:]|machine translation provided by\b)")
DISALLOWED_REPLACEMENT=re.compile("[\u0000\uFFFD\u200B\u00AD]")
FLAGS={'keep_unknown_country_date':True,'exact_genre_quotas':s.TARGET,'preliminary_counter_unchanged':s.WORDS.pattern,'url_email_word_count_policy':'mask before contextual tokenization','position_convention':'Python Unicode code-point offsets into the original retained Stage-1 text, half-open, preserved by masks'}

def preserve(c):
    return c if c in '\n\r' else ' '
def clean(d):
    src=d['source'];g=d['genre'];t=d['text'];seen=[]
    def expect(pattern,reason,only=None,replacement=None):
        for m in pattern.finditer(t):
            if only is not None and not only(m):continue
            u=m.end()
            if reason=='url':u=m.start()+len(m.group().rstrip(".,;:!?)]"))
            v=replacement(m.group()) if replacement else ''
            v=v.replace('\n',' ').replace('\r',' ')
            if u>m.start():seen.append((m.start(),u,reason,v))
    if BOT_TRANSLATION.search(t):return None,[], 'explicit_machine_origin'
    expect(URL,'url');expect(MAIL,'email')
    expect(ENTITY,'html_entity',lambda m:html.unescape(m.group())!=m.group(),html.unescape)
    expect(CODE,'confirmed_code_markup');expect(HTML,'known_html_tag')
    expect(DISALLOWED_REPLACEMENT,'isolated_technical_control')
    if g=='news' or g=='blog':
        expect(MEDIA_CREDIT,'copyrighted_media_credit',lambda m:bool(CREDIT_COMMONS.search(m.group())))
    if g=='encyclopedia':expect(CITATION,'wiki_editorial_marker');expect(WIKI_FILES,'wiki_file_markup')
    if src=='Project Gutenberg':
        expect(PG_INIT,'gutenberg_production_metadata');expect(PG_ILL,'gutenberg_illustration_caption')
        expect(PG_PAGE,'gutenberg_pagination');expect(PG_EMPH,'gutenberg_underscore_markup')
        for m in PG_TOC.finditer(t,0,min(len(t),6000)):
            p=m.end();seenrows=0;bad=0;z=p
            for line in t[p:p+2200].splitlines(keepends=True):
                if not line.strip():bad+=1;z+=len(line);continue
                if not PG_TOC_ROW.fullmatch(line.strip()):break
                if not re.search(r"(?i)(?:\bchapter\b|^\s*(?:[ivxlcdm]{1,8}|\d+)\s+[A-Z]|\s\d{1,3}\s*$)",line):break
                seenrows+=1;z+=len(line)
            if seenrows>=3:
                seen.append((m.start(),z,'gutenberg_verified_toc',''))
    if g in ('conversation','speech'):expect(ORAL_STAGE,'nonlexical_stage_direction')
    if not seen:return t,[],None
    # Maximal intervals preserve source offsets; precedence chooses the enclosing exact marker.
    out=[];starts=0;diff=[];last=-1
    for a,z,why,v in sorted(seen,key=lambda k:(k[0],-k[1],k[2])):
        if z<=starts:continue
        if a<starts:
            # Partial overlap of two technical spans is tracked with its actual disjoint contribution.
            a=starts;v=''
        out.append(t[starts:a]);r=t[a:z];v=v if len(v)<=len(r) and '\r' not in r and '\n' not in r else ''
        out.append(v+''.join(preserve(x) for x in r[len(v):]));starts=z
        diff.append([a,z,why,s.wordcount(r),s.wordcount(v)])
    out.append(t[starts:])
    x=''.join(out)
    if len(x)!=len(t) or x.count('\n')!=t.count('\n'):raise ValueError('offset/newline drift')
    return x,diff,None

def good_original(d):
    if len(d['sha256'])!=64 or s.HASH(d['text'].encode())!=d['sha256'] or d['words']!=s.wordcount(d['text']):raise ValueError('source row drift')
    if 'OANC/charlotte'==d['source']:raise ValueError('disputed source')
def staging(full,sur,dbpath,receipt,out):
    inputs={full.name:STAGE1,sur.name:SURPLUS}
    if any(s.strong(p)!=inputs[p.name] for p in (full,sur)):raise ValueError('unapproved corpus hash')
    rc=json.loads(receipt.read_text())
    if rc['pool_identity']!=POOL or rc['release_sha256']!=STAGE1 or rc['sha256']!=SURPLUS:raise ValueError('source receipt drift')
    key=s.HASH(s.dump([inputs,s.strong(Path(__file__)),s.strong(Path(s.__file__)),s.strong(receipt)]).encode())
    db=sqlite3.connect(dbpath); s.rows_db(db);db.execute('create table if not exists origin(id text primary key, baseline integer, rawhash text, genre text, source text, n int)')
    db.execute('create table if not exists edits(id text primary key, patches text, final_words int, admitted int, status text)')
    db.execute('create table if not exists run(key text primary key, summary text)')
    cached=db.execute('select key,summary from run').fetchone()
    if cached:
        if cached[0]!=key:raise ValueError('stage2 input/configuration differs, use a new DB')
        return db,json.loads(cached[1])
    if db.execute('select 1 from origin limit 1').fetchone():raise ValueError('partial uncommitted database must use a fresh path')
    count=collections.Counter();orig=collections.defaultdict(collections.Counter);modes=collections.Counter();by_genre=collections.defaultdict(collections.Counter)
    cctx=zstd.ZstdCompressor(level=3)
    with db:
        for i,path in enumerate((full,sur)):
            original=i==0
            for j,d in enumerate(s.zlines(path)):
                good_original(d);src,g,z=d['source'],d['genre'],d['id'];n=d['words'];h0=d['sha256'];grp='stage1' if original else 'surplus'
                count[grp+'_documents']+=1; count[grp+'_words']+=n
                before=s.check_doc(d,lambda d:True)
                if before and before!='explicit_synthetic_or_mt_disclosure':raise ValueError('stage1 accepted row admission drift '+before)
                db.execute('insert into origin values(?,?,?,?,?,?)',(z,int(original),h0,g,src,n))
                t,patch,err=clean(d)
                if before=='explicit_synthetic_or_mt_disclosure':err='explicit_machine_origin'
                if err:
                    modes[err]+=1;orig[grp][err+'_documents']+=1;by_genre[g][err+'_words']+=n
                    db.execute('insert into edits values(?,?,?,?,?)',(z,'[]',0,0,err));continue
                for a,b,tag,wd,wf in patch:modes[tag+'_spans']+=1;modes[tag+'_words_net']+=wd-wf
                n1=s.wordcount(t)
                after=None if g in ('conversation','speech') and n1<12 else s.language(t,n1)
                if not t.strip() or not n1 or after:err=after or 'empty_after_cleaning'
                h=s.HASH(t.encode());hn=s.HASH(s.normalized(t).encode());old=None
                if not err:
                    old=db.execute('select id,source,text_hash from docs where text_hash=? or normhash=?',(h,hn)).fetchone()
                    if old:
                        err=('exact' if old[2]==h else 'normalized')+('_within_source' if old[1]==src else '_cross_source')
                if err:
                    modes[err]+=1;orig[grp][err+'_documents']+=1;by_genre[g][err+'_words']+=n
                    db.execute('insert into edits values(?,?,?,?,?)',(z,s.dump(patch),n1,0,err));continue
                d['text']=t;d['original_text_sha256']=h0;d['words']=n1;d['sha256']=h;d['original_stage1']=original;d['stage2_technical_spans']=patch
                db.execute('insert into docs values(?,?,?,?,?,?,?,?,?,?,?)',(z,src,g,n1,h,hn,s.site(d),s.dump(s.author_keys(d)),d['country'],s.rank(d),cctx.compress(s.dump(d).encode())))
                orig[grp]['clean_eligible_documents']+=1;orig[grp]['clean_eligible_words']+=n1;orig[grp]['words_delta_masking']+=n1-n
                by_genre[g][grp+'_clean_words']+=n1
                if patch:db.execute('insert into edits values(?,?,?,?,?)',(z,s.dump(patch),n1,1,'technical_spans_masked'))
                if j%25000==24999: print(s.dump({'intake_pass':grp,'documents_processed':j+1}),flush=True)
        for label,expect in [('stage1_documents',111117),('stage1_words',50_000_000),('surplus_documents',91966)]:
            if count[label]!=expect:raise ValueError((label,count[label],expect))
        info={'inputs':dict(count),'modes':dict(modes),'input_primary_and_reserve':orig,'eligible_before_overlap_by_genre':by_genre,
              'policy':FLAGS,'frozen_revisions':FROZEN_REVISIONS,'source_rights_per_document':True}
        db.execute('insert into files values(?,?,?)',('approved-stage1-plus-eligible-reserve',key,s.dump(info)))
        db.execute('insert into run values(?,?)',(key,s.dump(info)))
    return db,info

def partition(rows,ids,where,maxwords):
    grade=collections.defaultdict(collections.Counter);origcnt=collections.Counter()
    blocks=[];zs=zstd.ZstdCompressor(level=6,write_checksum=True);zz=zstd.ZstdDecompressor()
    bno=0;np=0;nw=0;hh=None;path=None;w=None;raw=None;bx=set()
    def close():
        nonlocal w,raw
        if w is None:return
        w.close();raw.close(); tmp.replace(path)
        blocks.append(dict(block=bno,filename=path.name,documents=np,preliminary_words=nw,sha256=s.strong(path),jsonl_sha256=hh.hexdigest(),genres=sorted(bx)))
        w=None;raw=None
    for ident,rawblob in rows:
        if ident not in ids:continue
        line=zz.decompress(rawblob)+b'\n';d=json.loads(line);n=d['words']
        if w is None or (np and nw+n>maxwords):
            close();bno+=1;np=0;nw=0;hh=hashlib.sha256();bx=set()
            path=where/f'clean-{bno:04d}.jsonl.zst';tmp=path.with_suffix('.part')
            raw=tmp.open('wb');w=zs.stream_writer(raw,closefd=False)
        w.write(line); hh.update(line);nw+=n;np+=1;bx.add(d['genre'])
        for k,v in [('genre',d['genre']),('source',d['source']),('country',d['country'] or '[unknown]'),('year',(d['date'] or '[unknown]')[:4] if d['date'] else '[unknown]'),('license',d['license']),('initial',str(d['original_stage1']))]:
            grade[k][v+'_documents']+=1;grade[k][v+'_words']+=n
        origcnt['stage1_retained' if d['original_stage1'] else 'reserve_chosen']+=1
        if d['stage2_technical_spans']:origcnt['modified_docs']+=1
    close()
    return blocks,grade,origcnt

def finish(db,info,where,limit):
    where.mkdir(parents=True,exist_ok=True)
    stats=s.overlap_audit(db);ids,genre=s.choose(db,s.TARGET)
    if any(v['shortfall'] for v in genre.values()):raise ValueError('post-clean exact quotas cannot be reached: '+s.dump(genre))
    b,meta,pre=partition(db.execute('select id,blob from docs order by genre,ordinal,id'),ids,where,limit)
    chosen_orig=set(x[0] for x in db.execute('select id from origin where baseline=1'))&ids
    before=collections.Counter();lost=collections.Counter()
    for i,g,n in db.execute('select id,genre,n from origin where baseline=1'):
        before[g]+=n
        if i not in chosen_orig:lost[g]+=1
    tables={'schema':'interal-en-mixed-clean2-v1','offset_units':'preserved document Unicode code points',
            'exact_quotas':genre,'blocks':b,'primary_kept':len(chosen_orig),
            'primary_not_reselected_documents_by_genre':lost,'selected':meta,'selected_summary':pre,'near_copy_scan':stats,'intake_audit':info}
    assert sum(x['preliminary_words'] for x in b)==sum(s.TARGET.values())
    assert sum(x['documents'] for x in b)==len(ids)
    s.put_json(where/'clean-manifest.json',tables)
    z=zstd.ZstdCompressor(level=6,write_checksum=True)
    with zstd.open(where/'audit-positions.jsonl.zst','wb',cctx=z) as w:
        for a,p,wc,e,reason in db.execute('select * from edits order by id'):
            w.write(s.dump({'id':a,'patches':json.loads(p),'words':wc,'admitted':bool(e),'reason':reason,'selected':a in ids}).encode()+b'\n')
    print(s.dump({'blocks':len(b),'clean_words':sum(x['preliminary_words'] for x in b),'checked_clean_documents':len(ids),'genre':genre,'same_stage1_docs':len(chosen_orig),'reserve_documents':pre['reserve_chosen']}),flush=True)

def main():
    a=argparse.ArgumentParser();a.add_argument('--corpus',type=Path,required=True);a.add_argument('--reserve',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--db',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--words-per-block',type=int,default=95000);a.add_argument('--repartition-ready-db',action='store_true');x=a.parse_args()
    if x.repartition_ready_db:
        if s.strong(x.corpus)!=STAGE1 or s.strong(x.reserve)!=SURPLUS or json.loads(x.receipt.read_text()).get('pool_identity')!=POOL:raise ValueError('input SHA mismatch')
        db=sqlite3.connect(x.db);r=db.execute('select key,summary from run').fetchone()
        if not r:raise ValueError('require full frozen normalized intake before re-partition')
        info=json.loads(r[1])
        if info.get('frozen_revisions')!=FROZEN_REVISIONS or db.execute('select count(*) from origin').fetchone()[0]!=203083:raise ValueError('invalid intake snapshot')
    else:
        db,info=staging(x.corpus,x.reserve,x.db,x.receipt,x.out)
    finish(db,info,x.out,x.words_per_block)
if __name__=='__main__':main()
