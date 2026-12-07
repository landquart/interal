#!/usr/bin/env python3
"""Restore only manifest-pinned original German sources used in V27."""
import argparse,concurrent.futures,hashlib,json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urldefrag

ACTIVE=(0,2,3,4,8,9,11,12,13,14,16,17,19,21,22,23,27,28,29)
PIN='fd39fc8a8bfeed42c775303449bf6a089dc925959eedf8194089f3446b7ce805'
digest=lambda b:hashlib.sha256(b).hexdigest()

def restore(manifest,out):
    b=manifest.read_bytes()
    if digest(b)!=PIN:raise ValueError('manifest pin differs')
    m=json.loads(b);out.mkdir(parents=True,exist_ok=True)
    def one(a):
        u=urldefrag(a['url']).url; p=out/a['cache_basename']; n=a['raw_bytes']
        if p.is_file():
            if digest(p.read_bytes())==a['raw_sha256']:return (a['url'],'already pinned')
            raise ValueError(f'not replacing mismatched {p}')
        with urlopen(Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=45) as f:
            data=f.read(n+1)
        if len(data)!=n or digest(data)!=a['raw_sha256']:
            raise ValueError(f'archive changed, restore literal pinned original: {u}')
        tmp=p.with_suffix('.partial');tmp.write_bytes(data);tmp.replace(p)
        return a['url'],'restored and pinned'
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for x in ex.map(one,(m[i] for i in ACTIVE)):print(*x)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    restore(a.manifest,a.out)
