"""Resolve 237 Archive-It GigaBlog aliases; do not modify any original texts, word counts or hashes."""
import argparse, io, json, re, hashlib, urllib.parse
from pathlib import Path
import zstandard as zstd

def run(a,b):
    if hashlib.file_digest(open(a,'rb'),'sha256').hexdigest()!='d862f1423bf2fea0d6b9c3f30e95a8d08be00858bbd2ca4e43ff8a28ffa20059': raise ValueError('unexpected primary blog snapshot')
    n=0; canon=set()
    with zstd.open(a,'rt',encoding='utf-8') as src,zstd.open(b,'wb',cctx=zstd.ZstdCompressor(level=7,write_checksum=True)) as out:
        for line in src:
            d=json.loads(line); key=d['url'].rstrip('/')
            if d['source']=='wayback.archive-it.org':
                u=re.search(r'/(https?):/+(gigasciencejournal\.com/blog/.+)$',d['url'])
                if not u: raise ValueError('unreviewed origin')
                original=u[1]+'://'+u[2]; key=original.rstrip('/')
                d['original_url']=original; d['publisher_site']='gigasciencejournal.com'; d['source']='gigasciencejournal.com'; d['attribution']['original_url']=original
                n+=1
            if key in canon: raise ValueError('duplicate original URL')
            canon.add(key)
            out.write((json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
    if n!=237: raise ValueError('unexpected alias count')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('output');x=a.parse_args();run(x.input,x.output)
