"""Download the official public Wiktextract archive in bounded verified ranges."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request,urlopen
from hashlib import file_digest
import json,os,time

URL="https://kaikki.org/dictionary/raw-wiktextract-data.jsonl.gz"
SIZE=3082476978
ETAG='"6ae50298-b7baddb2"'
EXPECTED="5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291"
STEP=64*1024*1024

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    path=out/"english-original-full.tarless.jsonl.gz"
    if path.exists() and path.stat().st_size!=SIZE:
        raise ValueError("wrong original sparse archive size")
    fd=os.open(path,os.O_CREAT|os.O_RDWR,0o600)
    os.ftruncate(fd,SIZE)
    def fetch(off):
        stop=min(SIZE,off+STEP)-1
        mark=out/f"range-{off}.done"
        if mark.is_file() and mark.read_text().strip()==ETAG:return
        url=URL+"?range-start="+str(off)
        for attempt in range(3):
            try:
                q=Request(url,headers={"Range":f"bytes={off}-{stop}","If-Range":ETAG,
                    "User-Agent":"Interal-research-reproducible-corpus-audit/1.0"})
                with urlopen(q,timeout=45) as f:
                    sent=f.headers.get("Content-Range","")
                    if f.status!=206 or sent!=f"bytes {off}-{stop}/{SIZE}":
                        raise ValueError(("unexpected exact range",f.status,sent,off))
                    if f.headers.get("ETag")!=ETAG:raise ValueError("source ETag changed during download")
                    p=off
                    while s:=f.read(1024*1024):
                        if p+len(s)>stop+1:raise ValueError("oversized response")
                        if os.pwrite(fd,s,p)!=len(s):raise OSError("short filesystem write")
                        p+=len(s)
                    if p!=stop+1:raise ValueError("truncated response")
                mark.write_text(ETAG+"\n")
                print("VERIFIED RANGE",off,stop,flush=True)
                return
            except Exception:
                if attempt==2:raise
                time.sleep(2**attempt)
    try:
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(fetch,range(0,SIZE,STEP)))
        os.fsync(fd)
    finally:
        os.close(fd)
    with path.open("rb") as f:h=file_digest(f,"sha256").hexdigest()
    r=dict(url=URL,size=SIZE,etag=ETAG,received_sha256=h,required_original_archive_sha256=EXPECTED,
           matched_exact_locked_snapshot=h==EXPECTED)
    (out/"full-archive-source-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    run(p.parse_args().out)
