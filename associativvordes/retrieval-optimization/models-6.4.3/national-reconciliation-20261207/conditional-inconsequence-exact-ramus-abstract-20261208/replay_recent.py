#!/usr/bin/env python3
"""Replay already verified history with a digest at the checkpoint and every new link."""
import argparse, gzip, hashlib, json, os, shutil, sqlite3, struct, tempfile, time
from contextlib import closing
from pathlib import Path
M=b'INTERAL643\x00PAGEDELTA\x01'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,message):
 if not x:raise ValueError(message)
def replay(base,out,rows,expected_base,verified_checkpoint):
 need(rows and not out.exists() and sha(base)==expected_base,'absent manifest, existing output, or wrong base')
 matches=[i for i,(_,_,target) in enumerate(rows) if target==verified_checkpoint]
 need(len(matches)==1,"verified checkpoint not uniquely on the exact chain")
 verify_from=matches[0]
 out=out.resolve()
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  staging=Path(tmp)/'index.sqlite'
  shutil.copyfile(base,staging)
  previous=expected_base
  for i,(delta,digest,target) in enumerate(rows):
   need(sha(delta)==digest,'wrong delta hash')
   with gzip.open(delta,'rb') as z, staging.open('r+b') as f:
    need(z.read(len(M))==M,'wrong format')
    length,=struct.unpack('>I',z.read(4));need(1<length<=8192,'invalid manifest header')
    r=json.loads(z.read(length))
    ps,n,num=r['page_size'],r['output_bytes'],r['changed_or_added_pages']
    hdr=f.read(100); rawps=int.from_bytes(hdr[16:18],'big'); current_ps=65536 if rawps==1 else rawps
    need(hdr[:16]==b'SQLite format 3\x00' and r['base_sha256']==previous and r['output_sha256']==target
         and ps==current_ps and ps in [512,1024,2048,4096,8192,16384,32768,65536]
         and staging.stat().st_size==r['base_bytes'] and n>=ps and n%ps==0 and 0<=num<=n//ps,'wrong chain link')
    f.truncate(n);last=-1
    for _ in range(num):
     i,=struct.unpack('>I',z.read(4)); page=z.read(ps)
     need(last<i<n//ps and len(page)==ps,'invalid or duplicate page')
     f.seek(i*ps); f.write(page);last=i
    need(not z.read(1),'trailing unaccounted delta bytes')
   if i>=verify_from:need(sha(staging)==target,'checkpoint or new chain output mismatch')
   previous=target
  with closing(sqlite3.connect(staging.as_uri()+'?mode=ro&immutable=1',uri=True)) as c:
   need(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'integrity failed')
  with staging.open('rb') as f:os.fsync(f.fileno())
  os.link(staging,out) # refuses to overwrite a competing output.
 return previous
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','manifest','output'):p.add_argument(k,type=Path)
 p.add_argument('--base-sha256',required=True);p.add_argument('--verified-checkpoint',required=True);a=p.parse_args()
 rows=[(a.manifest.parent/w,h,t) for w,h,t in [x.split() for x in a.manifest.read_text().splitlines() if x.strip()]]
 start=time.monotonic();result=replay(a.base,a.output,rows,a.base_sha256,a.verified_checkpoint)
 print(json.dumps({'applied':len(rows),'verified_checkpoint':a.verified_checkpoint,'output_sha256':result,'seconds':round(time.monotonic()-start,3)},sort_keys=True))
