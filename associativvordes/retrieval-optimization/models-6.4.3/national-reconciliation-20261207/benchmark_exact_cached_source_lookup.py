#!/usr/bin/env python3
"""Measure repeat-search speed only, never total linguistic analysis time."""
import argparse,gzip,hashlib,json,re,sqlite3,time,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
def run(cache,raw,queue,out):
 rx=re.compile(rb'"word"\s*:\s*"((?:[^"\\]|\\.)*)"')
 tasks={}
 for x in map(json.loads,gzip.open(queue,'rb')):
  w=(x.get('ref')or'').split('\t')[0]
  if x['language']!='en' or x['kind']!='external' or not x['comparator_can_affect_representative'] or not w or x['proof_links']:continue
  if len(tasks)>=100:break
  tasks[w]=True
 require(len(tasks)==100,'100 distinct pinned current priority lexical heads required')
 variants={json.dumps(w,ensure_ascii=a).encode()[1:-1]for w in tasks for a in (True,False)}
 with sqlite3.connect(cache.resolve().as_uri()+'?mode=ro',uri=True)as db:
  kept0=()
  cached=[]
  for i in range(5):
   t0=time.perf_counter()
   hit=[]
   for w in sorted(tasks):
    for i,w,p,h,z in db.execute('select * from raw where word=? order by line',(w,)):
     b=zlib.decompress(z);require(hashlib.sha256(b).hexdigest()==h,'cached exact line byte drift')
     hit.append((i,w,p,h))
   cached.append(time.perf_counter()-t0)
   v=tuple(sorted(hit))
   require(not kept0 or kept0==v,'not repeatable exact compiled retrieval');kept0=v
 t0=time.perf_counter();found=[]
 with gzip.open(raw,'rb')as f:
  for i,b in enumerate(f,1):
   w0=rx.search(b)
   if not w0 or not (w0[1] in variants or any(m[1] in variants for m in rx.finditer(b,w0.end()))):continue
   j=json.loads(b);w=j.get('word');p=j.get('pos')
   if j.get('lang_code')=='en' and w in tasks: found.append((i,w,p,hashlib.sha256(b.rstrip(b'\r\n')).hexdigest()))
 ts=time.perf_counter()-t0
 require(tuple(sorted(found))==kept0,'cached exact hits differ from independently streamed approved original')
 x=dict(exact_heads=len(tasks),exact_original_rows=len(found),all_original_row_hashes_identical=True,
     cache_lookup_seconds_by_run=[round(t,6)for t in cached],full_standalone_compressed_stream_seconds=round(ts,6),
     original_source_sha256=digest(raw),cache_sha256=digest(cache),exact_priority_queue_sha256=digest(queue),
     only_repeated_local_dictionary_lookup_not_total_research_speed=True)
 out.write_text(canon(x)+'\n');print(canon(x))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('cache','raw','queue','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.cache,a.raw,a.queue,a.out)
