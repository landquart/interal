#!/usr/bin/env python3
"""Same version-1 page-delta format, streamed directly from compressed SQLite."""
import argparse,gzip,hashlib,json,os,shutil,sqlite3,struct,tempfile
from contextlib import closing
from pathlib import Path
from replay_national_sqlite_page_delta import M,fail,pagesize,sha
def write(old,new,delta):
 osum=hashlib.sha256();nsum=hashlib.sha256();osize=nsize=count=0
 with gzip.open(old,'rb')as a,gzip.open(new,'rb')as b,tempfile.TemporaryFile()as changes:
  ps=pagesize(a.read(100));fail(ps==pagesize(b.read(100)),'SQLite source page sizes differ')
  a.seek(0);b.seek(0);ordinal=0
  while True:
   p=a.read(ps);q=b.read(ps)
   if not p and not q:break
   fail(len(p)in (0,ps) and len(q)in (0,ps),'non-integral page sizes')
   osum.update(p);nsum.update(q);osize+=len(p);nsize+=len(q)
   if q and p!=q:
    changes.write(struct.pack('>I',ordinal));changes.write(q);count+=1
   ordinal+=1
  fail(osize>=ps and nsize>=ps,'empty SQLite source')
  r=dict(base_sha256=osum.hexdigest(),output_sha256=nsum.hexdigest(),base_bytes=osize,output_bytes=nsize,
   page_size=ps,changed_or_added_pages=count,database_tables_untouched_by_reconstruction=True)
  hdr=json.dumps(r,sort_keys=True,separators=(',',':')).encode()
  changes.seek(0)
  with delta.open('xb')as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,compresslevel=9,mtime=0)as z:
   z.write(M);z.write(struct.pack('>I',len(hdr)));z.write(hdr);shutil.copyfileobj(changes,z,128*1024)
 return r|dict(delta_sha256=sha(delta),delta_bytes=delta.stat().st_size)
def restore(old,delta,out,expected):
 fail(sha(delta)==expected,'wrong page delta SHA-256')
 fail(not out.exists(),'refusing to overwrite an existing output')
 osum=hashlib.sha256();nsum=hashlib.sha256();osize=0
 out.parent.mkdir(parents=True,exist_ok=True)
 with gzip.open(delta,'rb')as z,gzip.open(old,'rb')as a,tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  fail(z.read(len(M))==M,'unknown delta format')
  ln,=struct.unpack('>I',z.read(4));fail(1<ln<=8192,'invalid header size')
  r=json.loads(z.read(ln));old_size,nsize,ps,count=(r[k]for k in ('base_bytes','output_bytes','page_size','changed_or_added_pages'))
  fail(ps in (512,1024,2048,4096,8192,16384,32768,65536) and not old_size%ps and not nsize%ps and 0<=count<=nsize//ps,'malformed SQLite extent')
  events=0
  def next_(prior):
   nonlocal events
   if events==count:return None,None
   p,=struct.unpack('>I',z.read(4));b=z.read(ps)
   fail(prior<p<nsize//ps and len(b)==ps,'invalid or duplicate page')
   events+=1;return p,b
  want,val=next_(-1);work=Path(tmp)/'index.sqlite'
  with work.open('xb')as f:
   for ordinal in range(max(old_size,nsize)//ps):
    p=a.read(ps)
    fail(len(p)==(ps if ordinal<old_size//ps else 0),'compressed old extent differs')
    osum.update(p);osize+=len(p)
    if ordinal>=nsize//ps:continue
    if want==ordinal:
     q=val;want,val=next_(ordinal)
    else:q=p
    fail(len(q)==ps,'unpatched output page missing')
    nsum.update(q);f.write(q)
   f.flush();os.fsync(f.fileno())
  fail(want is None and events==count and not a.read(1) and not z.read(1) and osize==old_size and
    osum.hexdigest()==r['base_sha256'] and nsum.hexdigest()==r['output_sha256'],'restored SQLite output hash drift')
  with closing(sqlite3.connect(work.as_uri()+'?mode=ro',uri=True))as db:
   fail(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'restored SQLite is not valid')
  os.replace(work,out)
 return r|dict(delta_sha256=expected,delta_bytes=delta.stat().st_size,exact_restore_verified=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['create','restore']);p.add_argument('base',type=Path);p.add_argument('target',type=Path);p.add_argument('delta',type=Path)
 p.add_argument('--expected-delta-sha256')
 a=p.parse_args()
 print(json.dumps(write(a.base,a.target,a.delta) if a.action=='create' else restore(a.base,a.delta,a.target,a.expected_delta_sha256),sort_keys=True))
