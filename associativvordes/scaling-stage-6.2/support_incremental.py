#!/usr/bin/env python3
"""Independent delta capture and relational union audit for support shards."""
import collections,json,sqlite3,time,sys,resource,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from support_join import sha,check,canon,ro,jobrun

def run(one,five,delta,ru,ri,de,di,glemm,vasmer,out):
 start=time.monotonic();delta.mkdir(exist_ok=True,parents=True);out.mkdir(exist_ok=True,parents=True);c=delta/'candidates.sqlite'
 if not c.exists():
  with sqlite3.connect(c) as d:
   d.execute('attach database ? as a',(str(five/'candidates.sqlite'),));d.execute('attach database ? as b',(str(one/'candidates.sqlite'),));check(not d.execute('select * from b.candidate except select * from a.candidate').fetchone(),'candidate prefix');d.execute('create table candidate(id text primary key,unit text,source_id text,language text,word text,gloss text,channel text)');d.execute('insert into candidate select * from a.candidate where id not in (select id from b.candidate) order by id')
 jobs=[('wiki',(ed,c,archive,idx,delta)) for ed,archive,idx in [('ru',ru,ri),('de',de,di)]]+[('glemm',(c,glemm,delta)),('vasmer',(c,vasmer,delta))]
 t=time.monotonic()
 with ProcessPoolExecutor(max_workers=3) as pool:rs=list(pool.map(jobrun,jobs))
 scan=time.monotonic()-t;before=time.monotonic();counts={}
 for name in ['wiki-ru','wiki-de','glemm','vasmer']:
  a=one/(name+'.sqlite');b=delta/(name+'.sqlite');f=five/(name+'.sqlite');target=out/(name+'.sqlite');check(not target.exists(),'fresh merge');d=sqlite3.connect(target);d.execute('pragma foreign_keys=on');d.execute('attach database ? as a',(str(a),));d.execute('attach database ? as b',(str(b),));d.execute('attach database ? as full',(str(f),));schema=d.execute("select name,sql from a.sqlite_master where type='table' order by rowid").fetchall();tables={}
  # The schemas were created in FK order. Union preserves all original rows, with conflicts rejected by PK.
  for table,sql in schema:d.execute(sql)
  with d:
   for table,sql in schema:
    d.execute(f'insert into main.{table} select * from a.{table} union select * from b.{table}')
    check(not d.execute(f'select * from main.{table} except select * from full.{table}').fetchone() and not d.execute(f'select * from full.{table} except select * from main.{table}').fetchone(),'merge difference '+name+'.'+table);tables[table]=d.execute('select count(*) from main.'+table).fetchone()[0]
  check(d.execute('pragma main.integrity_check').fetchall()==[('ok',)] and not d.execute('pragma main.foreign_key_check').fetchall(),'merged integrity');d.close();counts[name]={'counts':tables,'sha256':sha(target),'bytes':target.stat().st_size}
 r={'schema':'stage62-source-incremental-replay/1','deltaCandidates':sqlite3.connect(c).execute('select count(*) from candidate').fetchone()[0],'deltaCapture':rs,'deltaScanSeconds':scan,'mergeSeconds':time.monotonic()-before,'wallSeconds':time.monotonic()-start,'completeEqualsIncremental':True,'results':counts,'peakRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss};(out/'report.json').write_text(canon(r)+'\n');print(canon(r),flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:11]))
