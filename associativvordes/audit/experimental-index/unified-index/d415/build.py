"""Offline D415 replay. Requires Python 3.11+, uncompressed D414 and SWOW."""
import csv,hashlib,sqlite3,json,unicodedata,sys,collections,shutil,os,math
from decimal import Decimal
from pathlib import Path
here=Path(__file__).parent
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(x):return unicodedata.normalize("NFC",x.strip().lower())
def dump(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def swow(q,folder):
    terms={}
    for line in (here/'terms.txt').read_text().splitlines():
        key,*cols=line.split()
        assert key not in terms and len(cols)==3
        terms[key]={l:field.replace('_',' ').split(',') for l,field in zip(('en','de','es'),cols)}
    assert set(terms)=={x[0] for x in q('select form from d414_family')}
    data=[json.loads(p) for p, in q('select payload from d414_sense_input order by id')]
    wanted=collections.defaultdict(set)
    for r in data:
        lang=r['language'];w=norm(r['word'])
        for t in terms.get(r['form'],{}).get(lang,[]):
            wanted[lang].update([(w,norm(t)),(norm(t),w)])
    lookup={}
    for line in (here/'sources.sha256').read_text().splitlines():
        digest,name=line.split()
        src=folder/name
        assert sha(src)==digest
        lang=name[:2];key='R123' if '.R123' in name else 'R1'
        assert (lang,key) not in lookup
        hits=collections.defaultdict(list);cues=set()
        with src.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f,delimiter=',' if lang=='de' else '\t')
            assert next(reader)==['cue','response',key,'N',key+'.Strength']
            for row in reader:
                if not row:continue
                cue,response=norm(row[0]),norm(row[1]);cues.add(cue)
                if (cue,response) in wanted[lang]:
                    n,total=int(row[2]),int(row[3]);score=Decimal(row[4])
                    assert 0<=score<=1 and abs(Decimal(n)/total-score)<=max(Decimal("1e-12"),Decimal(1).scaleb(score.as_tuple().exponent)/2)
                    hits[cue,response].append([reader.line_num,n,total,row[4]])
        lookup[lang,key]=hits,cues
    assert len(lookup)==6
    def probe(lang,a,b):
        result={}
        for key in ('R1','R123'):
            hits,cues=lookup[lang,key]
            result[key]=hits.get((a,b),'pair_absent' if a in cues else 'cue_absent')
        return result
    for r in data:
        lang=r['language'];w=norm(r['word']);form=r['form']
        pairs=[]
        for t in terms.get(form,{}).get(lang,[]):
            a=norm(t)
            pairs.append(dict(target=t,self_pair=w==a,word_to_target=probe(lang,w,a),target_to_word=probe(lang,a,w)))
        def positive(d):
            return any(not p['self_pair'] and any(isinstance(v,list) and any(x[1]>0 for x in v) for v in p[d].values()) for p in pairs)
        status=('target_unset' if form not in terms else 'no_local_source' if not pairs else
                'both' if positive('word_to_target') and positive('target_to_word') else
                'direct_only' if positive('word_to_target') else 'reverse_only' if positive('target_to_word') else 'no_positive_nonself_pair')
        yield dict(id=r['id'],language=lang,word=r['word'],target=r['target'],status=status,pairs=pairs)

def wilson(k,n):
    if not (type(k)==type(n)==int and 0<=k<=n and n>0):raise ValueError((k,n))
    z=1.96;p=k/n;den=1+z*z/n
    m=(p+z*z/(2*n))/den
    w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return (0 if k==0 else m-w,1 if k==n else m+w)
def verdict(low,high,t):
    if high is not None and high<t:return 'below'
    if low>=t:return 'meets'
    return 'unknown'
def sample(ipm,k,n,t):
    if not math.isfinite(ipm) or ipm<0:raise ValueError(ipm)
    lo,hi=wilson(k,n)
    return verdict(ipm*lo,ipm*hi,t)
def primary(q):
    notes={}
    for line in (here/'notes.txt').read_text().splitlines():
        ids,reason=line.split('|')
        for k in ids.split():
            key='et11:membership:'+k
            assert key not in notes
            notes[key]=reason
    for i,l,s,family,lang,w,pos,g,target in q("""select h.id,h.lexeme,h.sense,h.family,h.language,h.word,h.pos,h.gloss,t.target
            from d414_history h join d414_family t on t.id=h.family where h.role='base' order by h.id"""):
        t={'noun':3,'verb':0.5}.get(pos)
        reason=notes.pop(i,None)
        assert not reason or t
        stage='pos_ineligible' if not t else 'reading_mismatch' if reason else 'needs_review'
        by_source=[]
        if t:
            for source,lo,hi,observed in q("select source_id,ipm_lower,ipm_upper,observed_spelling_ipm from ipm_lexeme_source where lexeme_id=? order by source_id",(l,)):
                assert 0<=lo and (hi is None or lo<=hi)
                state=verdict(0,hi,t)
                by_source.append(dict(source=source,IPM=[lo,hi],sense_IPM=[0,hi],threshold=state,
                    spelling_observation=observed,minimum_share_if_observation_were_pos_lemma=t/observed if observed and observed>0 else None))
            assert by_source
        yield dict(id=i,lexeme=l,sense=s,family=family,lang=lang,word=w,pos=pos,gloss=g,target=target,
                status=stage,reason=reason,T=t,sources=by_source,chain='unknown')
    assert not notes

def independent_scores(packet,first,second):
    """Import two independent answers to the same frozen input only."""
    digest=hashlib.sha256(dump(packet).encode()).hexdigest()
    for response,model in ((first,'qwen3.6-35b-a3b/latest'),(second,'deepseek-v4.1-flash')):
        if response.get('input_sha256')!=digest or response.get('model')!=model:
            raise ValueError('incorrect model or input')
        if not isinstance(response.get('reason'),str) or not response['reason'].strip():
            raise ValueError('missing justification')
        if any(type(response.get(k))!=int or not 0<=response[k]<=100 for k in ('Di','Pr','Sh')):
            raise ValueError('invalid score')
    lo,hi=sorted([first['Di'],second['Di']])
    return first['Di'],(lo,hi)

def run(base,folder,output,dry):
    assert __debug__ and sha(base)=='ca1942ea31f7d1bf9e93378b085bff0f423983b4bac06d76e64ecb0863745a39'
    src=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    q=src.execute
    obs=list(swow(q,folder));bases=list(primary(q))
    assert len({r['id'] for r in obs})==len(obs)==8188
    assert len({r['id'] for r in bases})==len(bases)==395
    assert sum(len(r['sources']) for r in bases)==1319
    assert sum(s['threshold']=='below' for r in bases for s in r['sources'])==57
    def digest(rows):
        return hashlib.sha256(b''.join((dump(r)+'\n').encode() for r in rows)).hexdigest()
    assert digest(obs)=='22a3b0fd7d441132d5de396c1e05452b731e7ce5e6602f9e2b9ea22f8935b0d7'
    assert digest(bases)=='42d717db13356a3e1c2201c290e3e385e709d3beb07f4f77ce8f2e74b7255e8a'
    active={i:json.loads(p) for i,p in q('select id,payload from d414_sense_input')}
    inputs=[]
    for o in obs:
        a=active[o['id']]
        assert (a['word'],a['language'],a['target'])==(o['word'],o['language'],o['target'])
        if a['status']!='needs_primary_and_evidence_check':continue
        # Both assessors must receive this same content, excluding all other answers.
        packet={k:a[k] for k in ('form','word','language','gloss','target')}
        packet['swow']=dict(status=o['status'],pairs=o['pairs'])
        inputs.append((o['id'],hashlib.sha256(dump(packet).encode()).hexdigest(),dump(packet)))
    assert len(inputs)==8008
    receipt=dict(swow=collections.Counter(o['status'] for o in obs),primary=collections.Counter(x['status'] for x in bases),
      rows=len(inputs),distinct_inputs=len(set(x[1] for x in inputs)),checksums=[digest(obs),digest(bases),digest(inputs)],
      source_ipm_unknown=116,paired_ratings=0,production_changed=False)
    print(dump(receipt))
    if dry:return
    tmp=output.with_suffix('.partial')
    assert not output.exists() and not tmp.exists()
    tmp.mkdir()
    try:
        for name,rows in [('swow',obs),('primary',bases)]:
            (tmp/(name+'.jsonl')).write_text(''.join(dump(x)+'\n' for x in rows))
        (tmp/'receipt.json').write_text(dump(receipt)+'\n')
        p=tmp/'interal-d415.sqlite'
        shutil.copyfile(base,p)
        c=sqlite3.connect(p)
        with c:
            c.execute('pragma foreign_keys=on')
            c.execute('begin immediate')
            c.execute('create table d415_swow(id text primary key references d414_sense_input(id), status text not null, data text not null check(json_valid(data)))')
            c.execute('create table d415_primary(id text primary key references d414_history(id),status text not null,data text not null check(json_valid(data)))')
            for table,rows in [('d415_swow',obs),('d415_primary',bases)]:
                c.executemany('insert into '+table+' values(?,?,?)',((r['id'],r['status'],dump(r)) for r in rows))
            c.execute('create table d415_pending(id text primary key references d414_sense_input(id),input_sha256 text not null,packet text not null check(json_valid(packet)))')
            c.executemany('insert into d415_pending values(?,?,?)',inputs)
            c.execute("""create view d415_chain_review as
             select fl.family,fl.language,count(p.id) as bases,
             count(case when p.status='needs_review' then 1 end) as pending_bases,
             count(case when p.status='reading_mismatch' then 1 end) as other_readings,
             count(case when p.status='pos_ineligible' then 1 end) as other_pos,
             'unknown' as primary_status
             from d414_family_language fl left join d414_history h
             on h.family=fl.family and h.language=fl.language and h.role='base'
             left join d415_primary p on h.id=p.id group by fl.family,fl.language""")
            c.execute("""create view d415_inputs as
             select s.id,s.model,s.lexeme,s.sense,s.status as scope_status,w.status as swow_status,
             json_extract(s.payload,'$.F') as F,json_extract(s.payload,'$.A') as A,
             json_extract(s.payload,'$.Pe') as Pe,p.input_sha256
             from d414_sense_input s join d415_swow w on s.id=w.id left join d415_pending p on s.id=p.id""")
            assert c.execute('select count(*),sum(bases),sum(pending_bases) from d415_chain_review').fetchone()==(672,395,242)
            assert c.execute('select count(*),count(input_sha256) from d415_inputs').fetchone()==(8188,8008)
            assert c.execute('select count(*),sum(ipm_upper is null) from ipm_lexeme_source').fetchone()==(56650,116)
            assert c.execute("select count(*) from d414_scope where status='undecided'").fetchone()==(21,)
            assert c.execute("select count(*) from d414_rank where projection='stage643_model_rank'").fetchone()==(4007,)
            assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
            assert not c.execute('pragma foreign_key_check').fetchall()
        c.close()
        os.replace(tmp,output)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
if __name__=='__main__':
    if not __debug__:raise RuntimeError("Run without -O")
    assert verdict(0,3,3)=='unknown' and verdict(3,3,3)=='meets'
    assert verdict(0,None,.5)=='unknown' and verdict(0,.4999,.5)=='below'
    assert sample(20,15,100,3)=='unknown' and sample(20,100,100,3)=='meets'
    assert sample(20,0,100,3)=='below'
    run(*map(Path,sys.argv[1:4]),dry='--dry-run' in sys.argv)
