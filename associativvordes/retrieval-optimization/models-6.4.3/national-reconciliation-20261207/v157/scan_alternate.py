#!/usr/bin/env python3
"""Exact immutable multilingual-edition source capture; no model assignments."""
import argparse, gzip, hashlib, json, pathlib, re
def run(a):
    expected={"en":"5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291","ru":"98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da"}[a.edition]
    with open(a.source,"rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
    if actual!=expected: raise ValueError(f"source-lock mismatch {actual} expected {expected}")
    wanted={k:set(v) for k,v in json.loads(pathlib.Path(a.targets).read_text()).items()}
    tokens={json.dumps(w,ensure_ascii=b).encode() for ws in wanted.values() for w in ws for b in (True,False)}
    rx=re.compile(rb'"word"\s*:\s*("(?:[^"\\]|\\.)*")')
    out=pathlib.Path(a.out);out.mkdir(exist_ok=True,parents=True)
    found=set();count=0;n=0;h=hashlib.sha256()
    def J(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    with gzip.open(a.source,"rb") as f, open(out/"records.jsonl.gz","wb") as raw, gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as g:
      for n,b in enumerate(f,1):
        if not any(m[1] in tokens for m in rx.finditer(b)):continue
        d=json.loads(b);l=d.get("lang_code");w=d.get("word");pos=d.get("pos")
        if l not in wanted or w not in wanted[l]:continue
        found.add((l,w,pos));count+=1
        row=dict(edition=a.edition,source_sha256=actual,line=n,raw_sha256=hashlib.sha256(b.rstrip(b"\r\n")).hexdigest(),raw_line_sha256=hashlib.sha256(b).hexdigest(),record=d)
        s=(J(row)+"\n").encode();h.update(s);g.write(s)
    receipt=dict(source_sha256=actual,source_bytes=pathlib.Path(a.source).stat().st_size,edition=a.edition,source_lines=n,records=count,exact_heads=len(found),unique_language_words=len({(l,w)for l,w,p in found}),targets_sha256=hashlib.sha256(pathlib.Path(a.targets).read_bytes()).hexdigest(),records_uncompressed_sha256=h.hexdigest(),license="Wiktionary CC BY-SA / GFDL; Wiktextract extraction",model_assignments=0)
    (out/"receipt.json").write_text(J(receipt)+"\n");print(J(receipt))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("edition");p.add_argument("source");p.add_argument("targets");p.add_argument("out");run(p.parse_args())
