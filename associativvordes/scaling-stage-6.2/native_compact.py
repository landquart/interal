#!/usr/bin/env python3
"""Compact locked EtymDB graph: deterministic complete proposal traversal, batch checkpoints.
No inferred linguistic identity or membership. Only source-native graph traversal.
"""
import argparse,array,collections,csv,hashlib,json,mmap,os,resource,sqlite3,sys,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
PINS={'etymdb_values.csv':'cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','etymdb_links_index.csv':'eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d','etymdb_links_info.csv':'d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10','articles.csv':'1ed5e4c0232d2370597a793cd6f763acd50846d132aecc3058349ba460f127e7'}
LANGS={'en','de','fr','es','it','ru'};FRAME='e7c5cad0cc927d94e363a3e03d9fa31776c97f1043b1cc3c23d836320f864342'
KINDS=['bor','cmpd+bor','cog','der','der(p)','der(s)','inh']
def check(b,msg):
 if not b:raise ValueError(msg)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def rows(p):
 with p.open(encoding='utf-8',newline='') as f:yield from csv.reader(f,delimiter='\t',quoting=csv.QUOTE_NONE)
def writearray(out,name,a):
 p=out/(name+'.bin')
 with p.open('wb') as f:a.tofile(f)
 return {'sha256':sha(p),'bytes':p.stat().st_size,'type':a.typecode}
def readarray(out,name,r):
 p=out/(name+'.bin');check(sha(p)==r['sha256'] and p.stat().st_size==r['bytes'],'cache bytes '+name);a=array.array(r['type']);
 with p.open('rb') as f:a.fromfile(f,r['bytes']//a.itemsize)
 return a

def build_cache(sources,frame,out):
 start=time.monotonic();check(sha(frame)==FRAME,'frame lock')
 for n,pin in PINS.items():check(sha(sources/n)==pin,'source '+n)
 ident={'pins':PINS,'frame':FRAME,'code':sha(Path(__file__)),'byteorder':sys.byteorder};out.mkdir(exist_ok=True,parents=True);receipt=out/'receipt.json'
 if receipt.exists():
  r=json.loads(receipt.read_text());check(r['identity']==ident,'cache lock');return {**r,'cacheHit':True,'elapsed':time.monotonic()-start}
 check(not any(out.iterdir()),'incomplete cache; preserve and rebuild')
 # Native IDs are canonical decimal strings within this exact source, not Interal lexical IDs.
 # Obtain actual maximum ID, never a heuristic bound on source coverage.
 maxid=0
 for row in rows(sources/'etymdb_values.csv'):maxid=max(maxid,int(row[0]))
 offsets=array.array('Q',[0])*(maxid+1);lines=array.array('I',[0])*(maxid+1);control=bytearray(maxid+1);n=0;offset=0
 with (sources/'etymdb_values.csv').open('rb') as f:
  for n,b in enumerate(f,1):
   x=b.rstrip(b'\r\n').decode('utf-8').split('\t');i=int(x[0]);check(str(i)==x[0] and not lines[i] and len(x)>=4,'native row');offsets[i]=offset;lines[i]=n;control[i]=x[1] in LANGS;offset+=len(b)
 check(n==1885106,'value count');groups={int(r[0]):list(map(int,r[1:])) for r in rows(sources/'etymdb_links_index.csv')};check(len(groups)==79711,'groups')
 ch=collections.defaultdict(list);parents=collections.defaultdict(list);counts=collections.Counter();expanded=0
 for j,(k,c,p) in enumerate(rows(sources/'etymdb_links_info.csv'),1):
  c=int(c);rp=int(p);counts[k]+=1
  for a in groups.get(rp,[rp]):
   check(0<=a<=maxid and 0<=c<=maxid and lines[a] and lines[c],'endpoint');ch[a].append((c,j,KINDS.index(k),rp));parents[c].append(a);expanded+=1
 check(j==724906,'relation count');relevant=bytearray(control);q=collections.deque(i for i,v in enumerate(control) if v)
 while q:
  for a in parents.get(q.popleft(),()):
   if not relevant[a]:relevant[a]=1;q.append(a)
 del parents,groups
 with sqlite3.connect(f'file:{frame}?mode=ro',uri=True) as f:expected={int(i) for i, in f.execute('select id from historical_anchor')}
 check({i for i in ch if relevant[i]}==expected and len(expected)==219619,'anchor denominator')
 ptr=array.array('I',[0]);child=array.array('I');rel=array.array('I');kind=array.array('B');rawpar=array.array('i')
 for i in range(maxid+1):
  for c,j,k,rp in ch.get(i,()):
   if relevant[c]:child.append(c);rel.append(j);kind.append(k);rawpar.append(rp)
  ptr.append(len(child))
 del ch
 data={k:writearray(out,k,v) for k,v in [('offsets',offsets),('lines',lines),('control',array.array('B',control)),('ptr',ptr),('child',child),('rel',rel),('kind',kind),('rawpar',rawpar)]};r={'identity':ident,'arrays':data,'nativeValues':n,'maxId':maxid,'expandedEdges':expanded,'relevantEdges':len(child),'anchors':len(expected),'seconds':time.monotonic()-start,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'cacheBytes':sum(v['bytes'] for v in data.values())};tmp=receipt.with_suffix('.partial');tmp.write_text(canon(r)+'\n');os.replace(tmp,receipt);return r
G={}
def initialize(sources,cache,receipt):
 global G
 G={k:readarray(cache,k,v) for k,v in receipt['arrays'].items()};G['rawfile']=(sources/'etymdb_values.csv').open('rb');G['raw']=mmap.mmap(G['rawfile'].fileno(),0,access=mmap.ACCESS_READ)
def native(i):
 p=G['offsets'][i];end=G['raw'].find(b'\n',p);b=G['raw'][p:end if end>=0 else len(G['raw'])];v=b.rstrip(b'\r').decode('utf-8').split('\t');check(v[0]==str(i),'source offset');return v[1],v[3],'\t'.join(v[4:]),G['lines'][i]
def compute(a):
 i=int(a);seen={i};q=collections.deque([i]);ev=set();ptr=G['ptr'];child=G['child'];rel=G['rel'];kind=G['kind'];rawpar=G['rawpar'];control=G['control']
 while q:
  p=q.popleft()
  for j in range(ptr[p],ptr[p+1]):
   c=child[j];ev.add((a,rel[j],str(p),str(c),KINDS[kind[j]],str(rawpar[j])))
   if c not in seen:seen.add(c);q.append(c)
 cand=sorted((a,str(n),*native(n)) for n in seen if control[n]);ev=sorted(ev);return a,cand,ev,digest([cand,ev])
def chunk(xs):return [compute(a) for a in xs]
def ro(p):return sqlite3.connect(f'file:{p}?mode=ro',uri=True)
def verify_completed(d):
 done={}
 for a,h in d.execute('select anchor,digest from completed order by anchor'):
  c=d.execute('select * from candidate where anchor=? order by anchor,native_id',(a,)).fetchall();e=d.execute('select * from evidence where anchor=? order by anchor,line,parent',(a,)).fetchall();check(digest([c,e])==h,'corrupt unit '+a);done[a]=h
 check(d.execute('select count(*) from candidate where anchor not in (select anchor from completed)').fetchone()[0]==0,'orphan candidate');check(d.execute('select count(*) from evidence where anchor not in (select anchor from completed)').fetchone()[0]==0,'orphan evidence');return done

def run(sources,frame,cache,out,pct,workers,interrupt=None,prior=None):
 t=time.monotonic();r=build_cache(sources,frame,cache);initialize(sources,cache,r);load=time.monotonic()-t;out.mkdir(exist_ok=True,parents=True);p=out/'native.sqlite';d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.execute('pragma synchronous=FULL');d.executescript('''create table if not exists meta(k text primary key,v text);create table if not exists candidate(anchor text,native_id text,language text,form text,gloss text,source_line integer,primary key(anchor,native_id)) without rowid;create table if not exists evidence(anchor text,line integer,parent text,child text,kind text,raw_parent text,primary key(anchor,line,parent)) without rowid;create table if not exists completed(anchor text primary key,digest text);''');identity=canon(r['identity']);old=d.execute("select v from meta where k='identity'").fetchone();check(old is None or old==(identity,),'checkpoint lock');d.execute('insert or ignore into meta values (?,?)',('identity',identity));d.commit()
 with ro(frame) as f:selected=[i for i, in f.execute('select id from historical_anchor order by priority,id limit ?',( (219619*pct+99)//100,))]
 if prior:
  check(not d.execute('select 1 from completed limit 1').fetchone(),'prior into nonempty db');d.execute('attach database ? as prior',(str(prior),));check(d.execute("select v from prior.meta where k='identity'").fetchone()==(identity,),'prior identity')
  with d:
   for tab in ('candidate','evidence','completed'):d.execute(f'insert into main.{tab} select * from prior.{tab}')
  d.execute('detach database prior')
 verified=verify_completed(d);check(set(verified)<=set(selected),'unsafe shrink');todo=[a for a in selected if a not in verified];batches=[todo[i:i+128] for i in range(0,len(todo),128)];processed=0
 begin=time.monotonic()
 import multiprocessing
 pool=None
 try:
  if workers==1:iterator=map(chunk,batches)
  else:
   # Fork shares read-only graph pages; only the parent writes the database.
   pool=ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('fork'));iterator=pool.map(chunk,batches)
  for group in iterator:
   with d:
    for a,c,e,h in group:d.executemany('insert into candidate values (?,?,?,?,?,?)',c);d.executemany('insert into evidence values (?,?,?,?,?,?)',e);d.execute('insert into completed values (?,?)',(a,h));processed+=1
   if interrupt is not None and processed>=interrupt:raise InterruptedError('controlled interruption after committed batch')
 finally:
  if pool:pool.shutdown(wait=True,cancel_futures=True)
 process=time.monotonic()-begin;check(len(verify_completed(d))==len(selected),'complete');check(d.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity');counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k in ('candidate','evidence','completed')};bylang=dict(d.execute('select language,count(*) from candidate group by language'));d.close();report={'pct':pct,'workers':workers,'priorUnits':len(verified),'newUnits':processed,'counts':counts,'byLanguage':bylang,'cacheBuildSeconds':r['seconds'],'cacheBytes':r['cacheBytes'],'cacheHit':r.get('cacheHit',False),'loadSeconds':load,'processSeconds':process,'seconds':time.monotonic()-t,'peakParentRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peakChildRSSKiB':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'databaseBytes':p.stat().st_size,'sha256':sha(p)};(out/'report.json').write_text(canon(report)+'\n');print(canon(report),flush=True);return report
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('sources','frame','cache','out')];p.add_argument('--percent',type=int,choices=[1,5,25,100],default=5);p.add_argument('--workers',type=int,choices=[1,2,4],default=1);p.add_argument('--interrupt',type=int);p.add_argument('--prior',type=Path);a=p.parse_args();run(a.sources,a.frame,a.cache,a.out,a.percent,a.workers,a.interrupt,a.prior)
