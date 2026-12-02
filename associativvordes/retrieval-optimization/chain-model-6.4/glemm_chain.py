#!/usr/bin/env python3
"""Checkpointed GLeMM fixed-stem candidate expansion. Input is archived route logs, not full GLeMM.
No gold or evaluation rows. No direction or membership inferred from GLeMM pairs.
"""
import collections as C,gzip,json,pathlib as P,sqlite3,sys,time,zipfile,resource
from chain_search import sha,js,LANG
try:
 from orjson import loads
except ImportError:
 loads=json.loads
PINS={'db':'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1','chain':'dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce','prov1':'d62c9a3de53628816a902e3228a3e885379b954cd528238d536b52e3766da3b2','prov2':'07edce4ff86193ed1933ef7a8abfbc7ae34efa9848f9bf62dec6321569e2ba04'}
def ro(p):return P.Path(p).resolve().as_uri()+'?mode=ro&immutable=1'
def paths(p1,p2):return [(p1,'64_resume/general/glemm-routes.jsonl.gz')]+[(p1,f'64_resume/bridge/{l}-routes.jsonl.gz') for l in sorted(LANG)]+[(p2,'64_resume/compound/glemm-routes.jsonl.gz')]
def records(p,path):
 with zipfile.ZipFile(p) as z,gzip.GzipFile(fileobj=z.open(path)) as f:
  for b in f:
   r=loads(b);a=r.get('fields',r.get('native_fields'));l=r['language'];w,_,v,_,s=a[:5]
   if s and w and v and l in LANG:yield l,w,v,s,r['source'],r['line'],r['raw_sha256'],a

def main(db,chain,prov1,prov2,out,phase):
 t=time.monotonic();out=P.Path(out);out.mkdir(parents=True,exist_ok=True);target=out/'glemm-overlay.sqlite';pinfile=out/'source-lock.json'
 actual={k:sha(v) for k,v in zip(PINS,(db,chain,prov1,prov2))};assert actual==PINS
 if pinfile.exists():assert loads(pinfile.read_bytes())==actual
 else:pinfile.write_text(js(actual)+'\n')
 d=sqlite3.connect(target);d.execute('pragma foreign_keys=ON');d.execute('pragma journal_mode=WAL');d.execute('pragma synchronous=FULL');d.execute('attach database ? as base',(ro(db),));d.execute('attach database ? as chain',(ro(chain),))
 d.executescript('''create table if not exists stem(language text,stem text,query text,chain_node integer,anchor_word text,source text,line integer,raw_sha256 text,fields text,primary key(language,stem,query)) without rowid;
 create table if not exists delta(query text,language text,word text,stem text,source text,line integer,raw_sha256 text,fields text,status text check(status='candidate_only'),primary key(query,language,word),foreign key(language,stem,query) references stem(language,stem,query)) without rowid;
 create table if not exists checkpoint(phase text,path text,observed integer,routed integer,primary key(phase,path)) without rowid;''')
 files=paths(prov1,prov2);assert phase in ('seed','expand','finish')
 if phase=='seed':
  anchors=C.defaultdict(list)
  for q,n,l,w in d.execute('select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node where w.depth>0 order by w.query,n.id'):
   if l in LANG:anchors[l,w].append((q,n))
  for p,path in files:
   if d.execute('select 1 from checkpoint where phase=? and path=?',(phase,path)).fetchone():continue
   stems={};observed=0
   for l,w,v,s,src,line,h,a in records(p,path):
    observed+=1
    for word in (w,v):
     for q,n in anchors.get((l,word),()):stems.setdefault((l,s,q),(n,word,src,line,h,js(a)))
   with d:
    d.executemany('insert or ignore into stem values(?,?,?,?,?,?,?,?,?)',((*k,*e) for k,e in sorted(stems.items())))
    d.execute('insert into checkpoint values(?,?,?,?)',(phase,path,observed,len(stems)))
   print(phase,path,observed,len(stems),flush=True)
 if phase=='expand':
  assert d.execute("select count(*) from checkpoint where phase='seed'").fetchone()[0]==len(files)
  stems=C.defaultdict(list)
  for l,s,q in d.execute('select language,stem,query from stem order by language,stem,query'):stems[l,s].append(q)
  d.execute('create temp table batch(query text,language text,word text,stem text,source text,line integer,raw_sha256 text,fields text,primary key(query,language,word)) without rowid')
  for p,path in files:
   if d.execute('select 1 from checkpoint where phase=? and path=?',(phase,path)).fetchone():continue
   candidates={};observed=routed=0
   for l,w,v,s,src,line,h,a in records(p,path):
    observed+=1;qs=stems.get((l,s))
    if not qs:continue
    routed+=1
    fields=js(a)
    for q in qs:
     for word in (w,v):candidates.setdefault((q,l,word),(s,src,line,h,fields))
   with d:
    d.execute('delete from batch');d.executemany('insert into batch values(?,?,?,?,?,?,?,?)',((*k,*v) for k,v in sorted(candidates.items())))
    d.execute('''insert or ignore into delta select b.*,'candidate_only' from batch b where not exists(select 1 from base.proposal p where p.query=b.query and p.language=b.language and p.word=b.word) and not exists(select 1 from chain.delta x where x.query=b.query and x.language=b.language and x.word=b.word)''')
    d.execute('insert into checkpoint values(?,?,?,?)',(phase,path,observed,routed))
   print(phase,path,observed,routed,len(candidates),flush=True)
 if phase=='finish':
  assert d.execute('select count(*) from checkpoint').fetchone()[0]==2*len(files)
  assert d.execute('pragma main.integrity_check').fetchone()==('ok',);assert not d.execute('pragma main.foreign_key_check').fetchall()
  assert not d.execute('''select 1 from stem s left join chain.witness w on w.query=s.query and w.node=s.chain_node left join chain.node n on n.id=w.node where w.depth is null or w.depth=0 or n.language<>s.language or n.word<>s.anchor_word limit 1''').fetchone()
  for l,s,q,n,w,src,line,h,fields in d.execute('select * from stem'):
   a=loads(fields);assert a[4]==s and w in (a[0],a[2])
  for q,l,w,s,src,line,h,fields,status in d.execute('select * from delta'):
   a=loads(fields);assert a[4]==s and w in (a[0],a[2]) and status=='candidate_only'
  assert not d.execute('select 1 from delta x join base.proposal p using(query,language,word) limit 1').fetchone()
  assert not d.execute('select 1 from delta x join chain.delta p using(query,language,word) limit 1').fetchone()
  result=dict(schema='stage64-glemm-chain-overlay/2',pins=actual,checkpoints=[list(x) for x in d.execute('select * from checkpoint order by phase,path')],stem_query_pairs=d.execute('select count(*) from stem').fetchone()[0],new_candidate_pairs=d.execute('select count(*) from delta').fetchone()[0],delta_languages=dict(d.execute('select language,count(*) from delta group by language')),new_memberships=0,production_changed=False,integrity=True,seconds=time.monotonic()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
  d.execute('pragma wal_checkpoint(TRUNCATE)');d.close();result['overlay_sha256']=sha(target);(out/'receipt.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2),flush=True);return
 d.close()
if __name__=='__main__':main(*sys.argv[1:])
