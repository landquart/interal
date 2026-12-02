"""Fetch only the publicly archived dlexDB annotated TSV ZIP member by checked ranges."""
import concurrent.futures as c
from pathlib import Path
import os
import json
import re
import subprocess
import zipfile
def get(home,i,a,b,total):
    dest=home/f"dlex-v2-frag-{i}.bin"
    hdr=home/f"dlex-v2-frag-{i}.headers"
    url=f"https://zenodo.org/records/15264903/files/dlex.zip?download=1&rangePart643={i}"
    subprocess.run(["curl","--retry","2","--max-time","150","-fsSL","-D",str(hdr),"-H",f"Range: bytes={a}-{b}",url,"-o",str(dest)],check=True)
    data=hdr.read_text()
    m=re.search(r"content-range: bytes (\d+)-(\d+)/(\d+)",data,re.I)
    if not m or tuple(map(int,m.groups()))!=(a,b,total) or dest.stat().st_size!=b-a+1:
        raise ValueError(f"invalid member fragment #{i}")
    return dest,a
if __name__=="__main__":
    h=Path(__file__).resolve().parent
    y=json.loads((h/"dlex-v2-select-range.json").read_text())
    lo=12722637;hi=lo+1152644718+512;total=y["total"]
    path=h/"dlex-v2-remote-sparse.zip"
    with c.ThreadPoolExecutor(max_workers=5) as p, path.open("r+b") as out:
        jobs=[p.submit(get,h,i,a,min(a+110000000-1,hi),total) for i,a in enumerate(range(lo,hi+1,110000000))]
        for task in c.as_completed(jobs):
            f,offset=task.result();out.seek(offset)
            with f.open("rb") as stream:
                import shutil
                shutil.copyfileobj(stream,out)
            f.unlink()
            print("verified chunk",offset,flush=True)
    with zipfile.ZipFile(path) as z,z.open("dlex/data/typposlem.tsv") as f:print(f.readline().decode().split("\t")[:13])
