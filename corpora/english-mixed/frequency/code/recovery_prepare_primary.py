#!/usr/bin/env python3
"""Materialize reusable clean primary documents independently of reserve recovery."""
import argparse,collections,hashlib,json
from pathlib import Path
import zstandard as zstd
import clean_stage2 as clean
import stage1_build as s

def create(inp,out,maxwords):
    if s.strong(inp)!=clean.STAGE1: raise ValueError('Stage 1 input checksum')
    out.mkdir(parents=True,exist_ok=True)
    stats=collections.Counter();phase=collections.Counter();seen=set();normalized=set();ids=set()
    zc=zstd.ZstdCompressor(level=6,write_checksum=True)
    block=0; blobs=[]; n=0; m=[]
    def flush():
        nonlocal block,n
        if not blobs:return
        block+=1
        x=out/f'clean-{block:04d}.jsonl.zst'
        tmp=x.with_suffix('.part')
        hh=hashlib.sha256()
        with tmp.open('wb') as f,zc.stream_writer(f,closefd=False) as w:
            for z,d in blobs: hh.update(z);w.write(z)
        tmp.replace(x)
        gs=sorted({d for _,d in blobs});m.append(dict(block=block,filename=x.name,documents=len(blobs),preliminary_words=n,sha256=s.strong(x),jsonl_sha256=hh.hexdigest(),genres=gs))
        blobs.clear(); n=0
    for d in s.zlines(inp):
        clean.good_original(d);src,g,z=d['source'],d['genre'],d['id'];original=d['sha256']
        if z in ids: raise ValueError('duplicate original ID '+z)
        ids.add(z);stats['read_docs']+=1;stats['read_words']+=d['words']
        before=s.check_doc(d,lambda d:True)
        if before and before!='explicit_synthetic_or_mt_disclosure':raise ValueError('stage1 accepted row admission drift '+before)
        t,patch,err=clean.clean(d)
        if before=='explicit_synthetic_or_mt_disclosure':err='explicit_machine_origin'
        if err:phase[err]+=1;continue
        nw=s.wordcount(t)
        after=None if g in ('conversation','speech') and nw<12 else s.language(t,nw)
        h=s.HASH(t.encode());hn=s.HASH(s.normalized(t).encode())
        if not t.strip() or not nw or after:phase[after or 'empty_after_cleaning']+=1;continue
        if h in seen or hn in normalized:phase['duplicate']+=1;continue
        seen.add(h);normalized.add(hn)
        d['text']=t;d['original_text_sha256']=original;d['sha256']=h;d['words']=nw;d['original_stage1']=True;d['stage2_technical_spans']=patch
        if blobs and n+nw>maxwords:flush()
        blobs.append((s.dump(d).encode()+b'\n',g));n+=nw;stats['eligible_words']+=nw;stats['eligible_docs']+=1
    flush()
    if stats['read_words']!=50_000_000 or stats['read_docs']!=111117:raise ValueError('stage1 corpus drift')
    s.put_json(out/'clean-manifest.json',dict(stage='working primary cache, not stage2 release',source_sha256=clean.STAGE1,blocks=m,stats=dict(stats),changes=dict(phase)))
    print(json.dumps(dict(stats)|dict(blocks=len(m),changes=dict(phase))),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('out',type=Path);a.add_argument('--words-per-block',type=int,default=95000);x=a.parse_args();create(x.input,x.out,x.words_per_block)
