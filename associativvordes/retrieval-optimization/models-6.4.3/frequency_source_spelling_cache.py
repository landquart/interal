"""Bit-for-bit reusable, never authoritative index of approved spelling-source rows."""
from hashlib import sha256
from pathlib import Path
from uuid import uuid4
import json,os,sqlite3
from collections import defaultdict
from inventory_model_frequency_scopes import digest
from replay_raw_ipm_sources import broad

CACHE_FORMAT="frequency-spelling-broad-exact-v1"
def identity(src):
    return [CACHE_FORMAT,src["id"],src["sha256"],src["records"]]
def index_valid(data,meta,src):
    try:
        p=json.loads(meta.read_text())
        return (p["source_identity"]==identity(src) and data.stat().st_size==p["index_bytes"] and
                p["index_sha256"]==digest(data) and p["exact_row_count"]==src["records"])
    except (OSError,ValueError,KeyError):
        return False
def build(data,meta,src,p):
    suffix="."+uuid4().hex+".tmp"
    tmp=data.with_name(data.name+suffix);m=meta.with_name(meta.name+suffix)
    try:
        fb=p.read_bytes()
        if sha256(fb).hexdigest()!=src["sha256"]:raise ValueError("approved frequency source changed")
        entries=json.loads(fb)
        del fb
        if len(entries)!=src["records"]:raise ValueError("not approved source evidence")
        db=sqlite3.connect(tmp)
        try:
            db.execute("PRAGMA journal_mode=OFF")
            db.execute("PRAGMA synchronous=OFF")
            db.execute("PRAGMA temp_store=FILE")
            db.execute("PRAGMA cache_size=-16000")
            db.execute("CREATE TABLE d(bucket TEXT NOT NULL, seq INTEGER NOT NULL, rk TEXT NOT NULL, word TEXT NOT NULL, val TEXT NOT NULL, PRIMARY KEY(bucket,seq)) WITHOUT ROWID")
            batch=[]
            for j,(rank,row) in enumerate(entries.items()):
                (w,c),=row.items()
                batch.append((broad(w),j,rank,w,json.dumps(c,allow_nan=False,separators=(",",":"))))
                if len(batch)==10000:
                    db.executemany("INSERT INTO d VALUES (?,?,?,?,?)",batch);batch.clear()
            if batch:db.executemany("INSERT INTO d VALUES (?,?,?,?,?)",batch)
            db.commit()
            checked=db.execute("SELECT COUNT(*) FROM d").fetchone()[0]
            if checked!=src["records"] or db.execute("PRAGMA quick_check").fetchone()[0]!="ok":
                raise ValueError("cache incomplete or corrupted")
        finally:
            db.close()
        r=dict(source_identity=identity(src),index_bytes=tmp.stat().st_size,
               index_sha256=digest(tmp),exact_row_count=checked)
        m.write_text(json.dumps(r,sort_keys=True)+"\n")
        # Atomic under races: databases with the same marker use the pinned
        # source and schema. A mismatch triggers safe verification/rebuild.
        os.replace(tmp,data);os.replace(m,meta)
    finally:
        tmp.unlink(missing_ok=True);m.unlink(missing_ok=True)
def wanted_source_rows(cache:Path,path:Path,src:dict,wanted:set):
    cache.mkdir(parents=True,exist_ok=True)
    token=sha256(json.dumps(identity(src),ensure_ascii=True).encode()).hexdigest()
    data=cache/(token+".sqlite");meta=cache/(token+".json")
    if digest(path)!=src["sha256"]:raise ValueError("source approved raw bytes changed")
    hit=index_valid(data,meta,src)
    if not hit:build(data,meta,src,path)
    result=defaultdict(list)
    ordered=sorted(wanted)
    uri=data.resolve().as_uri()+"?mode=ro&immutable=1"
    with sqlite3.connect(uri,uri=True) as c:
        c.execute("PRAGMA query_only=ON")
        for i in range(0,len(ordered),250):
            chunk=ordered[i:i+250]
            rows=c.execute("SELECT bucket,rk,word,val FROM d WHERE bucket IN ("+",".join("?" for _ in chunk)+") ORDER BY bucket,seq",chunk)
            for k,r,w,v in rows:result[k].append((r,w,json.loads(v)))
    return result,hit
