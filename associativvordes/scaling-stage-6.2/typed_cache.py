#!/usr/bin/env python3
"""Build immutable per-edition typed-source retrieval cache, then nested sample outputs.
All rows are source proposals. Scope is the frozen stage61 native source frame.
"""
import argparse, collections, gzip, hashlib, json, os, resource, sqlite3, sys, time, unicodedata
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).parent.parent/'stage61-proof'))
from historical_links import LANGMAP, LANGS, norm, sha, canon, check
FRAME='e7c5cad0cc927d94e363a3e03d9fa31776c97f1043b1cc3c23d836320f864342'
PINS={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'}
def ro(p): return sqlite3.connect(f'file:{p}?mode=ro',uri=True)
def selected(frame,pct):
 with ro(frame) as f:
  groups=collections.defaultdict(list)
  for ed,line,l,w,st in f.execute('select edition,line,language,word,stratum from element order by edition,stratum,priority,line'):groups[ed,st].append((ed,line,l,w))
  return sorted(x for g in groups.values() for x in g[:(len(g)*pct+99)//100])
def build(job):
 ed,archive,frame,out,pct=job;start=time.monotonic();archive=Path(archive);frame=Path(frame);out=Path(out)
 check(sha(archive)==PINS[ed] and sha(frame)==FRAME,'locked input');wanted=collections.defaultdict(list)
 for e,n,l,w in selected(frame,pct):wanted[l,norm(w)].append((e,n))
 dest=out/(ed+'.sqlite');tmp=dest.with_suffix('.partial');receipt=out/(ed+'.json');identity={'edition':ed,'archive':PINS[ed],'frame':FRAME,'percent':pct,'code':sha(Path(__file__))}
 if dest.exists():
  r=json.loads(receipt.read_text());check(r['identity']==identity and sha(dest)==r['sha256'],'cache lock');return {**r,'cacheHit':True,'replaySeconds':time.monotonic()-start}
 check(not tmp.exists(),'unfinished output; preserve and rebuild independently')
 d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768');d.executescript('''create table article(line integer primary key,language text,word text,pos text,raw_sha256 text,payload blob);create table link(seed_edition text,seed_line integer,line integer references article(line),channel text,source_slot integer,primary key(seed_edition,seed_line,line,channel,source_slot)) without rowid;''')
 counts=collections.Counter();n=0
 with gzip.open(archive,'rb') as f,d:
  for n,raw in enumerate(f,1):
   x=json.loads(raw);l=x.get('lang_code');w=x.get('word');p=x.get('pos')
   if l not in LANGS or not isinstance(w,str):continue
   counts['control']+=1;hits={(se,sl,'same_language_exact_spelling',-1) for se,sl in wanted.get((l,norm(w)),())}
   for i,link in enumerate(x.get('etymology_links',[])):
    if not isinstance(link,list) or len(link)!=2 or not all(isinstance(v,str) for v in link):continue
    surface,target=link;page,sep,frag=target.partition('#')
    if not sep or not page or not frag:continue
    label=frag.strip();m=label.rsplit('(',1);label=m[-1][:-1] if len(m)==2 and label.endswith(')') else label;ll=LANGMAP.get(norm(label))
    if ll is None:continue
    for form in {norm(surface),norm(page)}:
     hits.update((se,sl,'explicit_language_qualified_etymology_link',i) for se,sl in wanted.get((ll,form),()))
   if hits:
    d.execute('insert into article values (?,?,?,?,?,?)',(n,l,w,p,hashlib.sha256(raw).hexdigest(),raw));d.executemany('insert into link values (?,?,?,?,?)',((se,sl,n,ch,i) for se,sl,ch,i in sorted(hits)));counts['matched']+=1;counts['links']+=len(hits)
  check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
 d.close();check(n=={'ru':2737018,'de':1344153}[ed],'physical rows');r={'identity':identity,'counts':dict(counts),'rows':n,'seconds':time.monotonic()-start,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'sha256':sha(tmp),'bytes':tmp.stat().st_size};receipt.write_text(canon(r)+'\n');os.replace(tmp,dest);return r

def materialize(frame,cache,out,pct,prior=None):
 start=time.monotonic();out=Path(out);sel=selected(frame,pct);target=out/'typed.sqlite';tmp=out/'typed.partial';out.mkdir(parents=True,exist_ok=True);check(not target.exists() and not tmp.exists(),'fresh output');d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.executescript('''create table seed(edition text,line integer,language text,word text,primary key(edition,line)) without rowid;create table article(edition text,line integer,language text,word text,pos text,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;create table link(seed_edition text,seed_line integer,edition text,line integer,channel text,source_slot integer,primary key(seed_edition,seed_line,edition,line,channel,source_slot),foreign key(seed_edition,seed_line) references seed(edition,line),foreign key(edition,line) references article(edition,line)) without rowid;''')
 with d:d.executemany('insert into seed values (?,?,?,?)',sel)
 if prior:
  d.execute('attach database ? as prior',(str(prior),));check(not d.execute('select * from prior.seed except select * from main.seed').fetchone(),'prefix')
  with d:d.execute('insert into main.article select * from prior.article');d.execute('insert into main.link select * from prior.link')
 for ed in ('ru','de'):
  r=json.loads((cache/(ed+'.json')).read_text());check(r['identity']['percent']>=pct and r['identity']['frame']==FRAME and r['identity']['archive']==PINS[ed] and sha(cache/(ed+'.sqlite'))==r['sha256'],'cache pin')
  d.execute('attach database ? as c',(str(cache/(ed+'.sqlite')),));delta='and not exists (select 1 from prior.seed p where p.edition=l.seed_edition and p.line=l.seed_line)' if prior else ''
  with d:
   d.execute(f'insert or ignore into main.article select ?,a.* from c.article a where exists (select 1 from c.link l join main.seed s on (s.edition,s.line)=(l.seed_edition,l.seed_line) where a.line=l.line {delta})',(ed,)) if False else None
   # Start with small seed relation and use the cache link primary key; avoid correlated scans of all articles.
   d.execute(f'insert or ignore into main.article select distinct ?,a.* from main.seed s join c.link l on (s.edition,s.line)=(l.seed_edition,l.seed_line) join c.article a on a.line=l.line where 1 {delta}',(ed,))
   d.execute(f'insert into main.link select l.seed_edition,l.seed_line,?,l.line,l.channel,l.source_slot from main.seed s join c.link l on (s.edition,s.line)=(l.seed_edition,l.seed_line) where 1 {delta}',(ed,))
  d.execute('detach database c')
 if prior:d.execute('detach database prior')
 check(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
 counts={t:d.execute('select count(*) from '+t).fetchone()[0] for t in ('seed','article','link')};rows=d.execute('select channel,count(*) from link group by channel').fetchall();d.close();os.replace(tmp,target);return {'pct':pct,'counts':counts,'channels':dict(rows),'seconds':time.monotonic()-start,'bytes':target.stat().st_size,'sha256':sha(target),'incremental':bool(prior)}
def eq(a,b,tables):
 with ro(a) as d:
  d.execute('attach database ? as b',(str(b),))
  for t in tables:
   check(not d.execute(f'select * from main.{t} except select * from b.{t}').fetchone() and not d.execute(f'select * from b.{t} except select * from main.{t}').fetchone(),'difference '+t)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('ru',type=Path);p.add_argument('de',type=Path);p.add_argument('output',type=Path);p.add_argument('--workers',type=int,default=2);p.add_argument('--percent',type=int,default=100);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True);t=time.monotonic();jobs=[(ed,str(v),str(a.frame),str(a.output),a.percent) for ed,v in [('ru',a.ru),('de',a.de)]]
 if a.workers==1:rs=list(map(build,jobs))
 else:
  with ProcessPoolExecutor(max_workers=a.workers) as pool:rs=list(pool.map(build,jobs))
 print(canon({'seconds':time.monotonic()-t,'workers':a.workers,'results':rs}),flush=True)
