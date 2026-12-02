#!/usr/bin/env python3
"""Full locked frequency source lookup. Spelling observations are never sense-level IPM.
Calculation is identical to scaling-stage-6.2/frequency_mass.py calculate/scan.
Missing sources/categories are not inferred per word. No new weights or thresholds.
"""
import collections as C,hashlib,json,math,sqlite3,pathlib as P,sys,time,unicodedata as U,zipfile,os
W={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
PIN='082bc3623b70346bee11bd53ecc290814ee5d8c66a79046819c58463fd826f78'
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè'));RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def nfc(w):return U.normalize('NFC',w)
def fold(w):return ''.join(c for c in U.normalize('NFD',nfc(w).lower()) if not U.category(c).startswith('M'))
def project(w):return ''.join(RU.get(c,c) for c in w) if w and all(c in RU or c in '- ' for c in w) else None
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def calculate(sources,obs):
 cats=C.defaultdict(list)
 for s in sources:cats[s['category']].append((s['id'],obs[s['id']]))
 total=sum(W[g] for g in cats);F=0.;I=0.;unknown=False;details={}
 for cat,values in cats.items():
  weight=W[cat]/total;v=None if any(x[1] is None for x in values) else sum(x[1] for x in values)/len(values);f=100 if v is None else min(100,math.log1p(v)/math.log(301)*100);F+=weight*f
  if v is None:unknown=True
  else:I+=weight*v
  details[cat]={'weight':weight,'sourceIds':[i for i,_ in values],'averageIpm':[0,v],'F':[0,f]}
 return {'F':[0,min(100,F)],'weighted_IPM':[0,None if unknown else I],'categories':details,'sense_IPM_certified':False}
def lookup(d,l,w,mode='exact'):
 need(mode in ('exact','projection'),'mode');need(mode!='projection' or l=='ru','projection scope');w=nfc(w);sources=[json.loads(p) for (p,) in d.execute('select payload from source where language=? order by ordinal',(l,))];need(sources,'language sources');obs={};records=[]
 for s in sources:
  if mode=='exact':hits=list(d.execute('select rank,spelling,ipm from raw indexed by raw_folded where source=? and folded=? order by rank',(s['id'],fold(w))))
  else:hits=list(d.execute('select rank,spelling,ipm from raw indexed by raw_projection where source=? and projected=? order by rank',(s['id'],w)))
  exact=[];hitlist=[]
  for rank,sp,ipm in hits:
   m='source_transliteration' if mode=='projection' else 'exact' if nfc(sp)==w else 'case_or_diacritic_variant';hitlist.append(dict(rank=rank,spelling=sp,ipm=ipm,match=m))
   if m!='case_or_diacritic_variant':exact.append(ipm)
  upper=sum(exact) if exact else None if mode=='projection' else 0 if s['coverage']=='full' else s['cutoffIpm'] if s['coverage']=='truncated' else None;obs[s['id']]=upper;records.append(dict(source=s['id'],coverage=s['coverage'],cutoffIpm=s['cutoffIpm'],upper_IPM=upper,hits=hitlist))
 return dict(language=l,word=w,mode=mode,observations=records,**calculate(sources,obs))
def build(archive,out):
 t=time.monotonic();need(sha(archive)==PIN,'frequency archive lock');out.mkdir(exist_ok=True,parents=True);p=out/'frequency.sqlite.partial';dest=out/'frequency.sqlite';need(not p.exists() and not dest.exists(),'preserve checkpoint');d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-65536');d.execute('pragma synchronous=FULL');d.executescript('''create table source(id text primary key,ordinal integer unique,language text,category text,payload text);create table raw(source text references source(id),rank text,spelling text,ipm real,folded text,projected text,primary key(source,rank)) without rowid;create table meta(key text primary key,value text);''');counts={}
 with zipfile.ZipFile(archive) as z:
  lock=z.read('source-lock.json');sources=json.loads(lock)['sources'];need(len(sources)==23 and sum(s['records'] for s in sources)==8250110,'frequency census')
  with d:
   d.executemany('insert into source values (?,?,?,?,?)',((s['id'],i,s['language'],s['category'],js(s)) for i,s in enumerate(sources)));d.execute('insert into meta values (?,?)',('source_lock',hashlib.sha256(lock).hexdigest()));d.execute('insert into meta values (?,?)',('archive_sha256',PIN));d.execute('insert into meta values (?,?)',('semantics','raw source spelling IPM; exact or projection upper bounds; no certified sense IPM'))
  for s in sources:
   raw=z.read(s['id']);need(len(raw)==s['bytes'] and hashlib.sha256(raw).hexdigest()==s['sha256'],'source pin '+s['id']);x=json.loads(raw);del raw;need(len(x)==s['records'],'source count');n=0;buf=[]
   with d:
    for rank,entry in x.items():
     need(rank.isascii() and rank.isdigit() and isinstance(entry,dict) and len(entry)==1,'row');w,ipm=next(iter(entry.items()));need(isinstance(w,str) and w.strip() and isinstance(ipm,(int,float)) and not isinstance(ipm,bool) and math.isfinite(ipm) and ipm>=0,'IPM');buf.append((s['id'],rank,w,ipm,fold(w),project(nfc(w)) if s['language']=='ru' else None));n+=1
     if len(buf)>=20000:d.executemany('insert into raw values (?,?,?,?,?,?)',buf);buf.clear()
    d.executemany('insert into raw values (?,?,?,?,?,?)',buf)
   counts[s['id']]=n;del x;print(s['id'],n,flush=True)
  with d:
   d.execute('create index raw_folded on raw(source,folded,rank)');d.execute('create index raw_projection on raw(source,projected,rank) where projected is not null');d.execute('create index source_language on source(language,ordinal)')
 need(d.execute('select count(*) from raw').fetchone()==(8250110,),'physical count');need(dict(d.execute('select source,count(*) from raw group by source'))==counts,'per source count');need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'integrity');d.close();os.replace(p,dest)
 with sqlite3.connect(ro(dest),uri=True) as db:
  samples=[lookup(db,l,w) for l,w in [('en','act'),('de','Akt'),('fr','action'),('es','acción'),('it','azione'),('ru','акт')]];samples.append(lookup(db,'ru','akt','projection'))
  need(all(r['F'][0]==0 and 0<=r['F'][1]<=100 and len(r['observations']) in (3,4,5) for r in samples),'lookup controls')
 (out/'frequency-sample.json').write_text(json.dumps(samples,ensure_ascii=False,indent=2,sort_keys=True)+'\n');r=dict(schema='stage64-full-frequency-lookup/1',archive_sha256=PIN,source_count=23,raw_rows=8250110,by_source=counts,db_sha256=sha(dest),bytes=dest.stat().st_size,source_pins_verified=True,sqlite_integrity_passed=True,sense_ipm_certified=False,formula_unchanged=True,source_weights=W,lookup_controls=len(samples),seconds=time.monotonic()-t);(out/'receipt.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FINISHED',js(r),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='build':build(P.Path(sys.argv[2]),P.Path(sys.argv[3]))
 elif sys.argv[1]=='lookup':
  with sqlite3.connect(ro(P.Path(sys.argv[2])),uri=True) as d:print(js(lookup(d,sys.argv[3],sys.argv[4],sys.argv[5] if len(sys.argv)>5 else 'exact')))
 else:raise ValueError('mode')
