#!/usr/bin/env python3
"""Stage 1 only: validate documents, deduplicate across providers, balance and emit JSONL/Zstd.
All raw candidate/output files and content-derived QA caches stay private; only software and aggregates belong in git.
Python >=3.11, zstandard, pycld2. See README for license and source-specific constraints.
"""
from __future__ import annotations
import argparse, collections, functools, hashlib, heapq, io, json, os, re, sqlite3, sys, tempfile, unicodedata, urllib.parse
from array import array
from pathlib import Path
import zstandard as zs
import pycld2 as cld

BASE=Path(__file__).resolve().parents[1]
SEED="interal-en-mixed-1.0-2026-12-20"
TARGET={"conversation":3_000_000,"speech":3_000_000,"journalism":4_000_000,"fiction":5_000_000,
        "encyclopedia":5_000_000,"news":10_000_000,"blog":10_000_000,"forum":10_000_000}
WORDS=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*",re.UNICODE)
REQUIRED=set("id text source genre url date country license words sha256".split())
# Do not exclude a newspaper merely for reporting on AI or machine translation.
# Only negative screens for explicit self-disclosure/stock answers. Full source restrictions add pre-admission gates.
MT=re.compile(r"(?:\A|\n)\s*(?:\*{0,2})(?:this (?:article|document|post|text|story|page|answer) (?:was|has been|is) (?:entirely )?(?:automatically translated|machine[- ]translated|(?:written|generated) by (?:an? )?(?:AI\b|ChatGPT\b|a large language model))|as an ai language model[,.;:]|machine translation provided by\b)",re.I)
SEEDBYTES=SEED.encode()
HASH=lambda b:hashlib.sha256(b).hexdigest()
def dump(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def strong(path):
    with open(path,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def wordcount(t): return sum(1 for _ in WORDS.finditer(t))
def put_json(path,obj):
    tmp=Path(str(path)+".tmp"); tmp.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n"); os.replace(tmp,path)
def zlines(path):
    with open(path,"rb") as f, zs.ZstdDecompressor().stream_reader(f,read_across_frames=True) as z, io.TextIOWrapper(z,encoding="utf-8") as t:
        for i,line in enumerate(t,1):
            if not line.endswith("\n"): raise ValueError(f"{path.name}:{i} lacks newline")
            if not line.strip(): raise ValueError(f"{path.name}:{i} empty line")
            yield json.loads(line)
def country_ok(c):
    return c is None or isinstance(c,str) and bool(c.strip())
def author_keys(d):
    # A provider may set human_author(s) separately when author is a collective attribution.
    v=d.get('human_authors',d.get("author",d.get("authors")))
    if not v and d.get('speaker_id'): v=[d['speaker_id']]
    if not v and d.get('speaker_ids'): v=d['speaker_ids']
    if not v: return []
    if not isinstance(v,list): v=[v]
    keys=[]
    for a in v:
        if isinstance(a,dict): a=a.get('name') or a.get('display_name')
        if a and isinstance(a,str):
            k=' '.join(a.casefold().split())
            if d.get('source')=='Voice of America' and k in ('voa','voa news','voice of america','voa staff','voa news staff','voice of america staff'): continue
            if k not in ('unknown','anonymous','various','contributors','wikipedia contributors','wikinews contributors','multiple','various authors','collective') and not re.search(r'wikipedia.*contributors|wikinews.*contributors|contributors to .*wiki|wikimedia editors|english wikinews|unknown author',k):
                keys.append(k)
    return sorted(set(keys))
def site(d):
    if d.get("publisher_site"): return str(d["publisher_site"]).lower().strip()
    if d.get("blog_url"): return urllib.parse.urlsplit(d["blog_url"]).hostname or str(d["source"])
    return (urllib.parse.urlsplit(d.get('url') or '').hostname or d["source"]).lower().removeprefix('www.')
def normalized(t): return ' '.join(unicodedata.normalize("NFKC",t).casefold().split())
def language(t,n):
    if n<12: return 'too_short_to_classify'
    samples=t if len(t)<9000 else (t[:2800]+' '+t[len(t)//2-1400:len(t)//2+1400]+' '+t[-2800:])
    try: reliable,_,details=cld.detect(samples.replace("\x00"," "),isPlainText=True,bestEffort=True)
    except cld.error: return 'unclassifiable_language'
    top=details[0]
    # Source catalogues must already identify English. Short turns allowed when English clearly first.
    if top[1]!='en' or top[2]<(65 if n>=65 else 50): return 'not_confidently_english'
    return None
def check_doc(d,allowed):
    if not isinstance(d,dict) or not REQUIRED <= set(d): raise ValueError("missing required keys")
    if type(d["text"])!=str or type(d["id"])!=str or not d["id"] or type(d["source"])!=str or not d["source"]: raise ValueError("bad ID/source/text")
    if d["genre"] not in TARGET or not country_ok(d["country"]) or not isinstance(d["license"],str) or not d["license"].strip(): raise ValueError("missing genre/country/license")
    if d["url"] is not None and not str(d["url"]).startswith(("http://","https://")): raise ValueError("unusable attribution URL")
    if d["date"] is not None and not isinstance(d["date"],str): raise ValueError("invalid date")
    text=d["text"]
    if not text.strip(): raise ValueError("empty text")
    if HASH(text.encode("utf-8"))!=d["sha256"]: raise ValueError(f"mismatching source SHA {d['id']}")
    n=wordcount(text)
    if type(d["words"])!=int or n!=d["words"]: raise ValueError(f"mismatching word count {d['id']} claimed {d['words']}, counted {n}")
    if not allowed(d): return 'source_or_license_not_admitted'
    if "\x00" in text: return 'invalid_character'
    if MT.search(text): return 'explicit_synthetic_or_mt_disclosure'
    if d['genre'] in ('conversation','speech') and n<12:
        # Keep short, attested utterances of an authenticated English transcript, even if CLD cannot classify.
        return None if n else 'empty_token_sequence'
    return language(text,n)
def rows_db(db):
    db.execute("PRAGMA journal_mode=DELETE")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE IF NOT EXISTS docs(id TEXT PRIMARY KEY, source TEXT NOT NULL, genre TEXT NOT NULL, words INT NOT NULL, text_hash TEXT NOT NULL UNIQUE, normhash TEXT NOT NULL UNIQUE, site TEXT, authors TEXT, country TEXT, ordinal TEXT NOT NULL, blob BLOB NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS files(name TEXT PRIMARY KEY, sha TEXT NOT NULL, stats TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS genre_order ON docs(genre,ordinal)")
def load_manifest(p):
    m=json.loads(Path(p).read_text()); seen=set()
    for spec in m['files']:
        pth=Path(spec['path'])
        if pth.is_absolute() or '..' in pth.parts or spec['path'] in seen: raise ValueError("unsafe or duplicate input path")
        seen.add(spec['path'])
        if not spec['accepted_sources'] or not spec['accepted_licenses'] or not spec['rights_evidence_urls']: raise ValueError("rights not attested")
    if not seen: raise ValueError("no corpus source packages")
    return m
def rank(d):
    # Prefer demonstrably recent journalism in the news genre, preserving provenance. Classical fiction is deliberately not reassigned dates.
    recency='1:' if d['genre']=='news' and str(d.get('date') or '')[:4]<'2014' else '0:'
    return recency+HASH(SEEDBYTES+b'\0'+d['id'].encode())
def ingest(base,manifest,db):
    rows_db(db); z=zs.ZstdCompressor(level=3)
    old={n:h for n,h in db.execute("SELECT name,sha FROM files")}
    expected={s['path'] for s in manifest['files']}
    if set(old)-expected: raise ValueError("stale source not in incoming manifest; start a fresh snapshot DB")
    for spec in manifest['files']:
        path=base/spec['path']; sha=strong(path); name=spec['path']
        # Bind licensing/acceptance rules themselves into a resume checkpoint.
        receipt=HASH((sha+"\0"+dump(spec)+"\0"+HASH(Path(__file__).read_bytes())).encode())
        if sha!=spec['sha256']: raise ValueError("source changed: "+name)
        if name in old:
            if old[name]!=receipt: raise ValueError("old cache is distinct, use new DB: "+name)
            continue
        stats=collections.Counter(); dup=collections.Counter(); per_source=collections.Counter()
        allowed=lambda d:d["source"] in spec['accepted_sources'] and d['license'] in spec['accepted_licenses']
        with db:
            for d in zlines(path):
                stats['input_documents']+=1
                stats['input_words']+=d.get('words',0)
                reason=check_doc(d,allowed)
                if reason: stats['excluded_'+reason]+=1;continue
                h=d['sha256']; nh=HASH(normalized(d['text']).encode('utf-8'))
                prev=db.execute("SELECT id,source,text_hash,normhash FROM docs WHERE id=? OR text_hash=? OR normhash=? ORDER BY ordinal",(d['id'],h,nh)).fetchall()
                if prev:
                    if any(i==d['id'] and sh!=h for i,s,sh,nn in prev): raise ValueError("same ID different content: "+d['id'])
                    i,s,sh,nn=prev[0]; exact=any(x[2]==h for x in prev)
                    cat=('exact' if exact else 'whitespace_case_unicode')+('_within_source' if s==d['source'] else '_cross_source')
                    stats['excluded_duplicate_'+cat]+=1;dup[f"{s} <-> {d['source']} ({cat})"]+=1;continue
                order=rank(d)
                db.execute("INSERT INTO docs VALUES(?,?,?,?,?,?,?,?,?,?,?)",(d['id'],d['source'],d['genre'],d['words'],h,nh,site(d),dump(author_keys(d)),d['country'],order,z.compress(dump(d).encode())))
                stats['eligible_documents']+=1;stats['eligible_words']+=d['words'];per_source[d['source']]+=1
            if strong(path)!=sha: raise ValueError('input changed while reading: '+name)
            db.execute("INSERT INTO files VALUES(?,?,?)",(name,receipt,dump(dict(counts=stats,duplicates=dup,eligible_documents_by_source=per_source))))
        print(name,dict(stats),flush=True)


@functools.lru_cache(maxsize=60_000)
def word_key(w):
    return int.from_bytes(hashlib.blake2b(w.encode(),digest_size=8).digest(),'little')
def tokenlist(t):
    return [w.group(0) for w in WORDS.finditer(unicodedata.normalize("NFKC",t).casefold().replace("’","'"))]
def anchors(ws):
    # Anchor selection depends on the first two tokens, not offset in document. Small edits do not
    # shift all subsequent windows. Hash only about 1/79 10-grams to limit CPU and memory.
    out=set(); k=10; prev=0
    for i,w in enumerate(ws):
        cur=word_key(w)
        if i and i+8<len(ws) and ((prev^(cur>>7))%79==0):
            out.add(word_key('\x1e'.join(ws[i-1:i+9])))
        prev=cur
    return out
def full_shingles(ws):
    return {word_key('\x1e'.join(ws[i:i+10])) for i in range(len(ws)-9)}
def overlap_audit(db):
    sig=HASH(("near-stage2-within-v1\0"+dump(list(db.execute("SELECT name,sha FROM files ORDER BY name")))).encode())
    db.execute("CREATE TABLE IF NOT EXISTS overlap_result(id TEXT PRIMARY KEY, retained_id TEXT, mode TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS overlap_info(sig TEXT PRIMARY KEY, audit TEXT NOT NULL)")
    cached=db.execute("SELECT audit FROM overlap_info WHERE sig=?",(sig,)).fetchone()
    if cached: return json.loads(cached[0])
    with db:
        db.execute("DELETE FROM overlap_result")
        db.execute("DELETE FROM overlap_info")
        seen=collections.defaultdict(list); prior=[];counts=collections.Counter();pairs=collections.Counter()
        observed=collections.Counter(); dec=zs.ZstdDecompressor()
        for ds,genre,src,n,blob in db.execute("SELECT id,genre,source,words,blob FROM docs ORDER BY genre,ordinal,id"):
            d=json.loads(dec.decompress(blob));ws=tokenlist(d['text'])
            if len(ws)<80:counts['too_short_for_near_scan']+=1;continue
            aa=anchors(ws); counts['scanned_eligible_docs_ge80']+=1
            if len(aa)<2: counts['fewer_than_two_anchors']+=1
            common=collections.Counter()
            for a in aa:
                ls=seen.get(a)
                if ls is not None and len(ls)<=24: common.update(ls)
            quarantine=False; sh=None
            for ix,k in sorted(common.items(),key=lambda x:(-x[1],x[0])):
                old,og,osrc,on,an=prior[ix]
                within=(osrc==src and og==genre)
                scope='within_source' if within else 'cross_source'
                # A shortlist, not a proof that no shorter shared passages exist.
                if k<max(2,.38*min(an,len(aa))):continue
                if max(n,on)>5*min(n,on): continue
                counts[scope+'_shortlist_pairs']+=1
                if sh is None: sh=full_shingles(ws)
                ob=db.execute("SELECT blob FROM docs WHERE id=?",(old,)).fetchone()[0]
                osh=full_shingles(tokenlist(json.loads(dec.decompress(ob))['text']))
                denom=min(len(sh),len(osh))
                if not denom:continue
                coverage=len(sh & osh)/denom
                if coverage>=0.50:
                    observed['; '.join(sorted((src,osrc)))]+=1
                    if coverage>=.90 and min(n,on)>=.75*max(n,on):
                        db.execute("INSERT INTO overlap_result VALUES (?,?,?)",(ds,old,'high_document_overlap'))
                        pairs['; '.join(sorted((src,osrc)))]+=1
                        counts['quarantined_'+scope+'_near_copies']+=1;quarantine=True;break
                    counts['other_partial_overlap_pairs_retained']+=1
            if quarantine:continue
            ix=len(prior); prior.append((ds,genre,src,n,len(aa)))
            for a in aa:
                bucket=seen[a]
                if len(bucket)<=24:bucket.append(ix)
        summary={'counts':dict(counts),'quarantined_by_source_pair':dict(pairs),'pairs_with_ge_50pct_shorter_text_coverage':dict(observed),
            'method':'All exact/normalized hashes compared across entire eligible pool, regardless of length. Additional within- and cross-source near-overlap screen: eligible docs >=80 tokens, hashed content-dependent 10-gram anchors, >24-posting anchors ignored, bounded candidate length ratio and anchor threshold. Exact 10-gram set overlap on shortlisted pairs; quarantine >=90% shorter-text coverage if shorter/longer length >=0.75. Near scan is not exhaustive.'}
        db.execute("INSERT INTO overlap_info VALUES(?,?)",(sig,dump(summary)))
    return summary

# Exact integer subset-sum. No document is shortened. Keep bitsets at sparse checkpoints, reconstruct one block at a time.
def tail_subset(entries,t):
    if t<1 or not entries:return []
    entries=[r for r in entries if 0<r[1]<=t]
    if not entries:return []
    mask=(1<<(t+1))-1;bits=1; checkpoints={0:1}; processed=0; step=48
    for i,r in enumerate(entries,1):
        bits |= (bits<<r[1])&mask; processed=i
        if not i%step: checkpoints[i]=bits
        if bits>>t:break
    need=bits.bit_length()-1; selected=[]
    end=processed
    while need and end:
        start=(end-1)//step*step; b=checkpoints[start]; arr=[]
        for r in entries[start:end]:
            arr.append(b); b|=(b<<r[1])&mask
        for before,r in reversed(list(zip(arr,entries[start:end]))):
            if (before>>need)&1: continue
            if need<r[1] or not ((before>>(need-r[1]))&1): raise RuntimeError("no subset witness")
            selected.append(r); need-=r[1]
        end=start
    if need: raise RuntimeError("tail reconstruction failed")
    return selected
def balanced(rows,genre,target):
    # Apply author/work/source caps to the entire eligible reservoir, not after subset selection:
    # any subsequent subset necessarily respects them. Group ordinary contributors by original source/host.
    # Source-designated single/predominant publishers (Slate/Hansard/Wikipedia/OANC) are tracked, not discarded.
    au=collections.Counter(); sites=collections.Counter(); excluded=collections.Counter(); buckets=collections.defaultdict(list)
    author_cap=target//20  # 5% of genre per individually attributed author
    site_cap=int(.45*target) if genre in ('blog','news','forum') else target+target//4
    work_cap=target//20 if genre=='fiction' else max(50_000,target//100)
    for r in rows:
        ident,n,host,author_s,ordkey=r; authors=json.loads(author_s or '[]')
        if n>work_cap: excluded['work_cap_documents']+=1;continue
        if sites[host]+n>site_cap: excluded['site_cap_documents']+=1;continue
        if any(au[a]+n>author_cap for a in authors):excluded['author_cap_documents']+=1;continue
        for a in authors: au[a]+=n
        sites[host]+=n
        buckets[host].append((ident,n,host,1 if ordkey.startswith('1:') else 0))
    # Weighted-by-words fair sampling across distinct available original hosts.
    h=[(v[0][3],0,k,0) for k,v in sorted(buckets.items()) if v]; heapq.heapify(h); out=[]
    while h:
        _,total,k,i=heapq.heappop(h); r=buckets[k][i];out.append(r[:3])
        if i+1<len(buckets[k]):heapq.heappush(h,(buckets[k][i+1][3],total+r[1],k,i+1))
    return out,dict(excluded)
def choose(db,target):
    chosen=set();report={}
    for g,t in target.items():
        rows=db.execute("SELECT id,words,site,authors,ordinal FROM docs WHERE genre=? AND NOT EXISTS (SELECT 1 FROM overlap_result o WHERE o.id=docs.id) ORDER BY ordinal,id",(g,))
        candidates,ex=balanced(rows,g,t)
        members={}
        if g=='forum':
            dec=zs.ZstdDecompressor();parent={i:json.loads(dec.decompress(b)).get('thread_id') for i,b in db.execute("SELECT id,blob FROM docs WHERE genre='forum'")}
            validids={r[0] for r in candidates}; blocks={}
            for i,n,h in candidates:
                group=parent.get(i) or i
                if group not in validids:
                    ex['orphan_answer_documents']=ex.get('orphan_answer_documents',0)+1;continue
                if group not in blocks: blocks[group]=[0,h];members[group]=[]
                blocks[group][0]+=n;members[group].append(i)
            candidates=[(key,v[0],v[1]) for key,v in blocks.items()]
        have=sum(r[1] for r in candidates)
        if have<=t: selected=candidates
        else:
            reserve=min(t//2,2_000_000) if g=='fiction' else min(t//6,160_000)
            base=[];other=[];sum0=0
            for r in candidates:
                if sum0+r[1]<=t-reserve:base.append(r);sum0+=r[1]
                else:other.append(r)
            selected=base+tail_subset(other,t-sum0)
            if sum(r[1] for r in selected)<t: # never invent short docs/alter prior counts to reach an exact total
                alt=tail_subset(candidates,t)
                if sum(r[1] for r in alt)>sum(r[1] for r in selected):selected=alt
        words=sum(r[1] for r in selected);ids=[ident for r in selected for ident in (members.get(r[0]) or [r[0]])];chosen.update(ids)
        report[g]={"target":t,"word_count":words,"shortfall":t-words,"documents":len(ids),"intact_selection_units":len(selected),"eligible_after_caps":have,"cap_rejections":ex}
    return chosen,report
def release_metadata(d,eula):
    if d['source'].startswith('OANC/'):
        if not eula:raise ValueError('full OANC human-readable end-user license required for export')
        d['license_full_text']=eula
    cc=re.fullmatch(r'CC[ -](BY(?:-NC)?(?:-SA)?)[ -](\d\.\d)',d['license'])
    if cc and not d.get('license_url'):d['license_url']='https://creativecommons.org/licenses/'+cc[1].lower()+'/'+cc[2]+'/'
    if d['genre']=='forum':
        d.setdefault('attribution',{'author':d.get('author'),'author_url':d.get('author_url'),'source':d['source'],'original_post':d['url'],'license':d.get('license_url')})
        d.setdefault('changes','Original complete eligible post rendered as text from HTML; title retained for questions; markup and page furniture removed.')
    return d

def build(base,manifest,db,out):
    ingest(base,manifest,db)
    return export_ready(base,db,out)
def export_ready(base,db,out):
    overlaps=overlap_audit(db)
    chosen,report=choose(db,TARGET)
    count=sum(x["word_count"] for x in report.values())
    filename="Interal_EN_Mixed_1.0.jsonl.zst" if count==sum(TARGET.values()) else "Interal_EN_Mixed_1.0.partial.jsonl.zst"
    out.mkdir(exist_ok=True,parents=True); path=out/filename;tmp=Path(str(path)+'.new')
    wh=hashlib.sha256(); stats=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0]))
    origins=collections.Counter();sums=collections.Counter(); language_evidence=collections.Counter()
    known_formats=collections.Counter(); writers=collections.Counter(); sites=collections.Counter(); title_count=0; decompress=zs.ZstdDecompressor()
    with open(tmp,"wb") as raw, zs.ZstdCompressor(level=8,threads=0,write_checksum=True).stream_writer(raw,closefd=False) as w:
        licfile=base/'oanc_hansard'/'OANC-license.txt'
        eula=licfile.read_text('utf-8') if licfile.exists() else None
        for id,blob in db.execute("SELECT id,blob FROM docs ORDER BY genre,ordinal,id"):
            if id not in chosen:continue
            ser=decompress.decompress(blob);d=json.loads(ser); n=d['words'];g=d['genre'];src=d['source']
            d=release_metadata(d,eula);ser=dump(d).encode('utf-8')
            if 'title' in d and d['title']:title_count+=1
            w.write(ser+b'\n');wh.update(ser+b'\n')
            for k,v in [('genre',g),('source',src),('genre_source',g+': '+src),('country',d['country'] or '[unknown]'),('license',d['license']),('original_site',site(d)),('year',str(d.get('date') or '[unknown]')[:4] if d.get('date') else '[unknown]')]:
                stats[k][v][0]+=1;stats[k][v][1]+=n
            for a in author_keys(d):writers[(g,a)]+=n
            sites[(g,site(d))]+=n
        w.flush(zs.FLUSH_FRAME)
    os.replace(tmp,path)
    by_author={g: max((k for (x,a),k in writers.items() if x==g),default=0) for g in TARGET}
    by_host={g:max((k for (x,h),k in sites.items() if x==g),default=0) for g in TARGET}
    summary={"stage":1,"status":"built_pending_replay" if count==sum(TARGET.values()) else "partial","required":sum(TARGET.values()),
       "date_policy":"See individual source registries; release dates are not treated as original publication automatically.",
       "word_pattern":WORDS.pattern,"word_count":count,"documents":len(chosen),"filename":filename,"bytes":path.stat().st_size,"sha256_compressed":strong(path),"sha256_jsonl":wh.hexdigest(),"seed":SEED,"genre_targets":report,"distributions_docs_words":stats,"max_individual_author_words_by_genre_where_known":by_author,"max_original_site_words_by_genre":by_host,"with_title":title_count,
       "overlap_audit":overlaps,"file_audit":{p:json.loads(x) for p,x in db.execute("SELECT name,stats FROM files ORDER BY name")}}
    put_json(out/"statistics.json",summary)
    return summary
def verify(path,meta):
    ds=collections.Counter();ns=collections.Counter();ids=set();sh=set();nh=set();h=hashlib.sha256()
    for d in zlines(path):
        if not REQUIRED<=d.keys():raise ValueError("missing key on reread")
        t=d['text'];s=HASH(t.encode());nn=HASH(normalized(t).encode());n=wordcount(t)
        if n!=d['words'] or s!=d['sha256'] or d['id'] in ids or s in sh or nn in nh:raise ValueError(f"roundtrip mismatch {d['id']}")
        ids.add(d['id']);sh.add(s);nh.add(nn);ds[d['genre']]+=1;ns[d['genre']]+=n;h.update(dump(d).encode()+b'\n')
    assert all(ns[g]==v['word_count'] and ds[g]==v['documents'] for g,v in meta['genre_targets'].items())
    assert sum(ns.values())==meta['word_count'] and len(sh)==len(ids)==meta['documents']
    assert h.hexdigest()==meta['sha256_jsonl'] and strong(path)==meta['sha256_compressed']
    return {"verified_documents":len(ids),"verified_words":sum(ns.values()),"unique_exact":len(sh),"unique_normalized":len(nh),"all_word_counts_and_text_sha256_recomputed":True,"compressed_sha256":strong(path),"uncompressed_sha256":h.hexdigest()}
def main():
    a=argparse.ArgumentParser();a.add_argument("command",choices=["build","ingest","verify"]);a.add_argument("--base",type=Path,default=BASE);a.add_argument("--manifest",type=Path);a.add_argument("--db",type=Path);a.add_argument("--out",type=Path);args=a.parse_args()
    base=args.base.resolve();out=(args.out or base/'output').resolve()
    if args.command=='ingest':
        with sqlite3.connect(str(args.db or base/'checkpoints'/'accepted.sqlite')) as db:
            ingest(base,load_manifest(args.manifest or base/'source-manifest.json'),db)
            print(dump({'eligible_by_genre':list(db.execute('SELECT genre,count(*),sum(words) FROM docs GROUP BY genre'))}))
        return
    if args.command=='build':
        mp=args.manifest or base/'source-manifest.json'
        with sqlite3.connect(str(args.db or base/'checkpoints'/'accepted.sqlite')) as db: s=build(base,load_manifest(mp),db,out)
    else:s=json.loads((out/'statistics.json').read_text())
    v=verify(out/s['filename'],s); put_json(out/'verified.json',v)
    print(dump({"documents":v['verified_documents'],"words":v['verified_words'],"checksum":v['compressed_sha256'],"status":s['status']}),flush=True)
if __name__=="__main__":main()

