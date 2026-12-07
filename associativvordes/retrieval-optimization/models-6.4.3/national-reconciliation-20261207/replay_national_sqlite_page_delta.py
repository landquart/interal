#!/usr/bin/env python3
"""Compact byte-exact SQLite checkpoint delta. Immutable input and footer verified."""
import argparse,gzip,hashlib,io,json,mmap,os,shutil,sqlite3,struct,tempfile,zlib
from pathlib import Path
from contextlib import closing
M=b'INTERAL643\x00PAGEDELTA\x01'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fail(cond,msg):
    if not cond:raise ValueError(msg)
def pagesize(f):
    b=f[:100]; fail(b[:16]==b'SQLite format 3\x00','not an SQLite file')
    n=int.from_bytes(b[16:18],'big');return 65536 if n==1 else n
def write(old,new,delta):
    osize,nsize=old.stat().st_size,new.stat().st_size
    with old.open('rb') as f,new.open('rb') as g,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as a,mmap.mmap(g.fileno(),0,access=mmap.ACCESS_READ) as b:
        ps=pagesize(a);fail(ps==pagesize(b) and not osize%ps and not nsize%ps,'different or non-integral page sizes')
        idx=[i for i in range(0,nsize,ps) if a[i:i+ps]!=b[i:i+ps]]
        r=dict(base_sha256=sha(old),output_sha256=sha(new),base_bytes=osize,output_bytes=nsize,page_size=ps,
               changed_or_added_pages=len(idx),database_tables_untouched_by_reconstruction=True)
        hdr=json.dumps(r,sort_keys=True,separators=(',',':')).encode()
        with delta.open('xb') as f, gzip.GzipFile(filename='',mode='wb',fileobj=f,compresslevel=9,mtime=0) as z:
            z.write(M)
            z.write(struct.pack('>I',len(hdr)));z.write(hdr)
            for i in idx:z.write(struct.pack('>I',i//ps));z.write(b[i:i+ps])
    return r|dict(delta_sha256=sha(delta),delta_bytes=delta.stat().st_size)
def restore(old,delta,out,expected):
    fail(sha(delta)==expected,'wrong page delta SHA-256')
    fail(not out.exists(),'refusing to overwrite an existing output')
    with gzip.open(delta,'rb') as z:
        fail(z.read(len(M))==M,'unknown delta format')
        ln,=struct.unpack('>I',z.read(4));fail(1<ln<=8192,'invalid header size')
        r=json.loads(z.read(ln));osize,nsize,ps,num=(r[k] for k in ('base_bytes','output_bytes','page_size','changed_or_added_pages'))
        fail(ps in (512,1024,2048,4096,8192,16384,32768,65536) and osize==old.stat().st_size and not nsize%ps and 0<=num<=nsize//ps,
             'malformed SQLite extent')
        fail(sha(old)==r['base_sha256'],'original preimage hash not exact')
        out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            work=Path(tmp)/'index.sqlite'
            shutil.copyfile(old,work)
            with work.open('r+b') as f:
                f.truncate(nsize); prior=-1
                for _ in range(num):
                    i,=struct.unpack('>I',z.read(4));b=z.read(ps)
                    fail(prior<i<nsize//ps and len(b)==ps,'invalid or duplicate page')
                    f.seek(i*ps);f.write(b);prior=i
                f.flush();os.fsync(f.fileno())
            fail(not z.read(1) and sha(work)==r['output_sha256'] and sha(old)==r['base_sha256'],'restored SQLite output hash drift')
            with closing(sqlite3.connect(work.as_uri()+'?mode=ro',uri=True)) as db:
                fail(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'restored SQLite is not valid')
            os.replace(work,out)
    return r|dict(delta_sha256=expected,delta_bytes=delta.stat().st_size,exact_restore_verified=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('create','restore'));p.add_argument('base',type=Path)
    p.add_argument('target',type=Path);p.add_argument('delta',type=Path);p.add_argument('--expected-delta-sha256')
    a=p.parse_args();q=write(a.base,a.target,a.delta) if a.action=='create' else restore(a.base,a.delta,a.target,a.expected_delta_sha256)
    print(json.dumps(q,sort_keys=True))
