"""Pinned, executable-free cache of language-specific explicit dictionary edges."""
from collections import defaultdict
from hashlib import sha256
from inspect import getsource,getsourcefile
from pathlib import Path
import gzip,json,os,tempfile
from inventory_model_frequency_scopes import digest

def source_revision(extract,alias,get_edges,norm,latin,plain):
    ops=(extract,alias,get_edges,norm,latin)
    provenance=sorted({getsourcefile(f) for f in ops})
    code="\0".join(getsource(f) for f in ops)+"\0"+"/".join(sorted(plain))
    code+="\0"+"\0".join(sorted(digest(Path(f)) for f in provenance))
    return sha256(("exact-serialized-edge-inventory-v1\0"+code).encode()).hexdigest()

def read_cache(path,source_identity):
    with gzip.open(path,"rb") as src:
        raw=src.readline()
        header=json.loads(raw)
        if header["identity"]!=source_identity:raise ValueError("unexpected cache identity")
        h=sha256();adj=defaultdict(list);count=0
        for ln in src:
            h.update(ln)
            key,values=json.loads(ln)
            k=tuple(key)
            if k in adj:raise ValueError("cache duplicates a source adjacency key")
            for item in values:
                to,w,pos,n,raw_digest,scopes,donor,slot,typ,part=item
                adj[k].append((tuple(to),w,pos,n,raw_digest,tuple(scopes),tuple(donor),slot,typ,part))
                count+=1
        metrics=header["metrics"]
        if h.hexdigest()!=header["body_sha256"] or count!=metrics["explicit_edges"] or len(adj)!=metrics["distinct_explicit_ancestor_forms"]:
            raise ValueError("compressed cache row coverage or bytes differ from recorded source")
    return adj,metrics

def write_cache(path,ident,adj,metrics):
    # Store only JSON values; loading cannot execute objects. Atomic replacement
    # leaves interrupted writes out of the authoritative path.
    path.parent.mkdir(parents=True,exist_ok=True)
    def ln(key,adj):
        return (json.dumps([key,adj[key]],ensure_ascii=False,separators=(",",":"))+"\n").encode()
    keys=sorted(adj);h=sha256()
    for k in keys:h.update(ln(k,adj))
    header=dict(identity=ident,metrics=metrics,body_sha256=h.hexdigest())
    fd,tmp=tempfile.mkstemp(prefix=".adjacency-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f,gzip.GzipFile(fileobj=f,mode="wb",mtime=0,compresslevel=3) as writer:
            writer.write((json.dumps(header,sort_keys=True,separators=(",",":"))+"\n").encode())
            for k in keys:writer.write(ln(k,adj))
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def collect(l,archive,pin,expected,cache,extract,revision):
    if cache is None:return extract(l,archive,pin,expected)
    identity=dict(language=l,source_sha256=pin,expected_lines=expected,source_revision=revision)
    cache_key=sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
    path=Path(cache)/(l+"-"+cache_key+".jsonl.gz")
    if path.is_file():
        # Validate original pinned edition even if its cached derivative exists.
        if digest(archive)!=pin:raise ValueError("digital source lock changed: "+l)
        try:
            g,r=read_cache(path,identity)
            if r["original_lines"]!=expected:raise ValueError("wrong cached dictionary extent")
            return g,r
        except (OSError,ValueError,TypeError,KeyError,EOFError):
            # A malformed cache is expendable, not evidence. The original will
            # be read directly and then atomically reinstalled.
            pass
    g,r=extract(l,archive,pin,expected)
    write_cache(path,identity,g,r)
    return g,r
