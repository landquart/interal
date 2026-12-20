#!/usr/bin/env python3
"""Private replay supplement. Freeze the *surplus* of the rights-admitted pool; the released corpus supplies the rest.
Inputs which failed rights/language/text checks never enter this supplement. Do not publish it in public Git.
"""
import argparse, contextlib, hashlib, io, json, os, sqlite3
from pathlib import Path
import zstandard as zstd
import build as b

def stamp(doc):
    # Stable identity of a source row as presented to selection, including the fields used for sorting/caps.
    return b.dump([doc['id'],doc['source'],doc['genre'],doc['sha256'],doc['words'],b.site(doc),b.author_keys(doc),doc['country'],b.rank(doc)])
def freeze(base,dbfile,release,where):
    where.mkdir(exist_ok=True,parents=True)
    stats=json.loads((release/'statistics.json').read_text())
    released={d['id'] for d in b.zlines(release/stats['filename'])}
    db=sqlite3.connect('file:'+str(dbfile.resolve())+'?mode=ro',uri=True)
    eula=(base/'oanc_hansard/OANC-license.txt').read_text('utf-8')
    path=where/'Interal_EN_Mixed_1.0.replay-surplus.jsonl.zst';tmp=Path(str(path)+'.new')
    h=hashlib.sha256();sup=0;total=0;dec=zstd.ZstdDecompressor()
    with zstd.open(tmp,'wb',cctx=zstd.ZstdCompressor(level=7,write_checksum=True)) as w:
        for i,blob in db.execute("SELECT id,blob FROM docs ORDER BY id"):
            d=json.loads(dec.decompress(blob));h.update(stamp(d).encode()+b'\n');total+=1
            if i in released:continue
            w.write(b.dump(b.release_metadata(d,eula)).encode()+b'\n');sup+=1
    tmp.replace(path)
    if total!=len(released)+sup:raise ValueError("published IDs absent from admission database")
    m={'filename':path.name,'sha256':b.strong(path),'release_name':stats['filename'],'release_sha256':stats['sha256_compressed'],
       'pool_identity':h.hexdigest(),'eligible_documents':total,'release_documents':len(released),'surplus_documents':sup,
       'files':list(db.execute("SELECT name,sha,stats FROM files ORDER BY name")),
       'purpose':'Private immutable replay aid; already admitted but unselected documents, including near-overlap quarantine. No explicitly rights-rejected source included. Attribute each document individually; no collective open license is claimed.'}
    b.put_json(where/'replay-receipt.json',m);return m
def replay(base,full,supp,out,dbfile):
    m=json.loads((supp/'replay-receipt.json').read_text());sur=supp/m['filename']
    if b.strong(sur)!=m['sha256'] or b.strong(full)!=m['release_sha256']:raise ValueError("input package checksum")
    if dbfile.exists():raise ValueError("use a fresh replay database")
    db=sqlite3.connect(dbfile);b.rows_db(db);zipper=zstd.ZstdCompressor(level=3);counter=0
    eula=(base/'oanc_hansard/OANC-license.txt').read_text('utf-8')
    with db:
        db.executemany("INSERT INTO files VALUES (?,?,?)",m['files'])
        for path in [full,sur]:
            for d in b.zlines(path):
                if not b.REQUIRED<=d.keys() or b.HASH(d['text'].encode())!=d['sha256'] or b.wordcount(d['text'])!=d['words']:raise ValueError("record identity/count failed")
                if d.get('source','').startswith('OANC/') and d.get('license_full_text')!=eula:raise ValueError("license integrity failed")
                # Derived export metadata may remain present; the export operation is idempotent.
                db.execute("INSERT INTO docs VALUES(?,?,?,?,?,?,?,?,?,?,?)",(d['id'],d['source'],d['genre'],d['words'],d['sha256'],b.HASH(b.normalized(d['text']).encode()),b.site(d),b.dump(b.author_keys(d)),d['country'],b.rank(d),zipper.compress(b.dump(d).encode())))
                counter+=1
    h=hashlib.sha256();dec=zstd.ZstdDecompressor()
    for (blob,) in db.execute("SELECT blob FROM docs ORDER BY id"):
        d=json.loads(dec.decompress(blob));h.update(stamp(d).encode()+b'\n')
    if h.hexdigest()!=m['pool_identity'] or counter!=m['eligible_documents']:raise ValueError("admitted pool differs")
    v=b.export_ready(base,db,out); check=b.verify(out/v['filename'],v)
    if check['compressed_sha256']!=m['release_sha256']:raise ValueError("replay bytes differ")
    ok={'admitted_pool_identity_sha256':h.hexdigest(),'eligible_documents':counter,'surplus_documents':m['surplus_documents'],'same_output_compressed_bytes':True,**check}
    b.put_json(out/'independent-replay.json',ok);return ok
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument("command",choices=['freeze','replay']);a.add_argument('--base',type=Path,required=True);a.add_argument('--db',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--release',type=Path,required=True);a.add_argument('--supplement',type=Path);args=a.parse_args()
    if args.command=='freeze':print(json.dumps({k:v for k,v in freeze(args.base,args.db,args.release,args.out).items() if k!='files'}))
    else:print(json.dumps(replay(args.base,args.release,args.supplement,args.out,args.db)))

