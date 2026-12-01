#!/usr/bin/env python3
"""Mass capture of exact pinned frequency observations, shared spelling profiles.
The same formulas/weights as stage 4.7. Neither spelling IPM nor projected IPM
is asserted for a canonical lexeme or sense. Unknown upper bounds stay null.
"""
import argparse,collections,hashlib,json,math,os,resource,sqlite3,time,unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from native_compact import sha,check,canon,ro,digest
from support_join import nfc,project
W={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
def fold(w):return ''.join(c for c in unicodedata.normalize('NFD',nfc(w).lower()) if not unicodedata.category(c).startswith('M'))
def queryset(path):
 with ro(path) as d:
  rows=[]
  for i,l,w,c in d.execute('select id,language,word,channel from candidate order by id'):
   rows.append((i,l,nfc(w),'exact'))
   if l=='ru' and c=='etymdb':rows.append((i,l,nfc(w),'projection'))
  return rows

def scan(job):
 root,s,queries,out=job;t=time.monotonic();root=Path(root);out=Path(out);path=root/s['id'];key=digest(s['id'])[:24];target=out/(key+'.sqlite');tmp=target.with_suffix('.partial');receipt=target.with_suffix('.json');identity={'source':s['sha256'],'querySHA':digest(queries),'codeSHA':sha(Path(__file__))};check(path.stat().st_size==s['bytes'] and sha(path)==s['sha256'],'source pin '+s['id'])
 if target.exists():
  r=json.loads(receipt.read_text());check(r['identity']==identity and sha(target)==r['sha256'],'checkpoint '+s['id']);return {**r,'cacheHit':True,'replaySeconds':time.monotonic()-t}
 check(not tmp.exists(),'unfinished source capture');words=collections.defaultdict(list);projected=set()
 for w,mode in queries:
  if mode=='exact':words[fold(w)].append(w)
  else:projected.add(w)
 d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.executescript('''create table raw(rank text primary key,spelling text,ipm real);create table hit(word text,mode text,rank text references raw(rank),match text,primary key(word,mode,rank)) without rowid;create table obs(word text,mode text,upper real,rows integer,primary key(word,mode)) without rowid;''');counts=collections.Counter();upper=collections.defaultdict(float);present=set();before=time.monotonic();data=json.loads(path.read_bytes());check(len(data)==s['records'],'record count');load=time.monotonic()-before
 with d:
  for rank,entry in data.items():
   check(rank.isascii() and rank.isdigit() and isinstance(entry,dict) and len(entry)==1,'row');w,ipm=next(iter(entry.items()));check(isinstance(w,str) and w.strip() and isinstance(ipm,(float,int)) and not isinstance(ipm,bool) and math.isfinite(ipm) and ipm>=0,'ipm')
   h=[]
   for q in words.get(fold(w),()):h.append((q,'exact',rank,'exact' if nfc(w)==q else 'case_or_diacritic_variant'))
   if projected and (p:=project(nfc(w))) is not None and p in projected:h.append((p,'projection',rank,'source_transliteration'))
   if h:
    d.execute('insert into raw values (?,?,?)',(rank,w,ipm));d.executemany('insert into hit values (?,?,?,?)',h)
    for q,mode,_,match in h:
     counts[q,mode]+=1
     if match!='case_or_diacritic_variant':upper[q,mode]+=ipm;present.add((q,mode))
  for q,mode in queries:
   hi=upper[q,mode] if (q,mode) in present else None if mode=='projection' else 0 if s['coverage']=='full' else s['cutoffIpm'] if s['coverage']=='truncated' else None
   d.execute('insert into obs values (?,?,?,?)',(q,mode,hi,counts[q,mode]))
 del data;check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'shard integrity');counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k in ('raw','hit','obs')};d.close();r={'sourceId':s['id'],'identity':identity,'counts':counts,'records':s['records'],'loadSeconds':load,'seconds':time.monotonic()-t,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'sha256':sha(tmp),'bytes':tmp.stat().st_size,'file':target.name};receipt.write_text(canon(r)+'\n');os.replace(tmp,target);return r

def schema(d):d.executescript('''create table source(id text primary key,payload text);create table raw(source text references source(id),rank text,spelling text,ipm real,primary key(source,rank)) without rowid;create table observation(language text,word text,mode text,source text references source(id),upper real,rows integer,primary key(language,word,mode,source)) without rowid;create table hit(language text,word text,mode text,source text,rank text,match text,primary key(language,word,mode,source,rank),foreign key(source,rank) references raw(source,rank),foreign key(language,word,mode,source) references observation(language,word,mode,source)) without rowid;create table profile(language text,word text,mode text,F_low real,F_high real,ipm_low real,ipm_high real,categories text,primary key(language,word,mode)) without rowid;create table candidate_profile(candidate text,language text,word text,mode text,primary key(candidate,mode),foreign key(language,word,mode) references profile(language,word,mode)) without rowid;create table meta(key text primary key,value text);''')
def calculate(sources,obs):
 cats=collections.defaultdict(list)
 for s in sources:cats[s['category']].append((s['id'],obs[s['id']]))
 total=sum(W[g] for g in cats);F=0.;I=0.;unknown=False;details={}
 for cat,values in cats.items():
  weight=W[cat]/total;v=None if any(x[1] is None for x in values) else sum(x[1] for x in values)/len(values);f=100 if v is None else min(100,math.log1p(v)/math.log(301)*100);F+=weight*f
  if v is None:unknown=True
  else:I+=weight*v
  details[cat]={'weight':weight,'sourceIds':[i for i,_ in values],'averageIpm':[0,v],'F':[0,f]}
 return 0,min(100,F),0,None if unknown else I,canon(details)

def materialize(root,candidates,shards,out,receipts,prior=None):
 start=time.monotonic();lock=json.loads((root/'source-lock.json').read_text());sources=lock['sources'];bylang=collections.defaultdict(list)
 for s in sources:bylang[s['language']].append(s)
 wanted=queryset(candidates);queries=sorted(set(x[1:] for x in wanted));target=out/'frequency.sqlite';tmp=target.with_suffix('.partial');check(not target.exists() and not tmp.exists(),'fresh frequency output');d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');schema(d)
 with d:d.executemany('insert into source values (?,?)',((s['id'],canon(s)) for s in sources));d.executemany('insert into meta values (?,?)',[('lock',sha(root/'source-lock.json')),('candidates',sha(candidates)),('algorithm','source-conditional-v1')])
 if prior:
  d.execute('attach database ? as prior',(str(prior),));check(d.execute("select value from prior.meta where key='lock'").fetchone()==(sha(root/'source-lock.json'),),'prior lock');check(not d.execute('select * from prior.source except select * from main.source').fetchone(),'prior sources')
  with d:
   for tab in ('raw','observation','hit','profile'):d.execute(f'insert into main.{tab} select * from prior.{tab}')
  d.execute('detach database prior')
 for r in receipts:
  sid=r['sourceId'];s=next(x for x in sources if x['id']==sid);l=s['language'];file=shards/r['file'];check(sha(file)==r['sha256'],'shard hash');d.execute('attach database ? as shard',(str(file),))
  with d:
   check(not d.execute('select 1 from shard.raw r join main.raw m on m.source=? and m.rank=r.rank where (m.spelling,m.ipm)<>(r.spelling,r.ipm) limit 1',(sid,)).fetchone(),'raw row conflict')
   d.execute('insert or ignore into main.raw select ?,rank,spelling,ipm from shard.raw',(sid,));d.execute('insert into main.observation select ?,word,mode,?,upper,rows from shard.obs',(l,sid));d.execute('insert into main.hit select ?,word,mode,?,rank,match from shard.hit',(l,sid))
  d.execute('detach database shard')
 oldkeys=set(d.execute('select language,word,mode from profile'));check(oldkeys<=set(queries),'old profiles outside frame')
 with d:
  for l,w,mode in queries:
   obs=dict(d.execute('select source,upper from observation where (language,word,mode)=(?,?,?)',(l,w,mode)));check(set(obs)=={s['id'] for s in bylang[l]},'observation completeness');computed=calculate(bylang[l],obs)
   if (l,w,mode) in oldkeys:check(d.execute('select F_low,F_high,ipm_low,ipm_high,categories from profile where (language,word,mode)=(?,?,?)',(l,w,mode)).fetchone()==computed,'stale profile')
   else:d.execute('insert into profile values (?,?,?,?,?,?,?,?)',(l,w,mode,*computed))
  d.executemany('insert into candidate_profile values (?,?,?,?)',wanted)
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');counts={k:d.execute('select count(*) from '+k).fetchone()[0] for k in ('source','raw','observation','hit','profile','candidate_profile')};d.close();os.replace(tmp,target);return {'counts':counts,'queryReuse':len(wanted)-len(queries),'oldProfiles':len(oldkeys),'materializeSeconds':time.monotonic()-start,'databaseSHA256':sha(target),'databaseBytes':target.stat().st_size}

def run(root,candidates,out,workers,prior=None):
 start=time.monotonic();out.mkdir(exist_ok=True,parents=True);shards=out/'shards';shards.mkdir(exist_ok=True);lock=json.loads((root/'source-lock.json').read_text());sources=lock['sources'];check(len(sources)==23 and sum(s['records'] for s in sources)==8250110,'lock coverage');queries=sorted(set(x[1:] for x in queryset(candidates)));priorKeys=set()
 if prior:
  with ro(prior) as d:priorKeys=set(d.execute('select language,word,mode from profile'))
  check(priorKeys<=set(queries),'prefix')
 remaining=set(queries)-priorKeys;bylang=collections.defaultdict(list)
 for l,w,mode in sorted(remaining):bylang[l].append((w,mode))
 jobs=[(str(root),s,bylang[s['language']],str(shards)) for s in sources]
 t=time.monotonic()
 if workers==1:receipts=list(map(scan,jobs))
 else:
  with ProcessPoolExecutor(max_workers=workers) as pool:receipts=list(pool.map(scan,jobs))
 elapsed=time.monotonic()-t;r=materialize(root,candidates,shards,out,receipts,prior);r.update({'schema':'stage62-mass-frequency/1','sources':receipts,'sourceRecords':sum(x['records'] for x in receipts),'workers':workers,'uniqueQueries':len(queries),'newQueries':len(remaining),'scanSeconds':elapsed,'wallSeconds':time.monotonic()-start,'parentPeakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'childPeakRSSKiB':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'senseIPMCertified':False});(out/'report.json').write_text(canon(r)+'\n');print(canon({k:v for k,v in r.items() if k!='sources'}),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('sources','candidates','out')];p.add_argument('--workers',type=int,default=3);p.add_argument('--prior',type=Path);a=p.parse_args();run(a.sources,a.candidates,a.out,a.workers,a.prior)
