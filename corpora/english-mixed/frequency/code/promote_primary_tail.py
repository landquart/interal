#!/usr/bin/env python3
"""Promote fully validated disjoint tail frames into the durable primary checkpoint."""
import argparse,hashlib,json,os,time
from pathlib import Path
import stage1_build as s

def run(primary,src,dst,want):
    selected=set(want);promoted=set();primary_conf=json.loads((dst/'engine-lock.json').read_text())
    p0=json.loads((primary/'clean-manifest.json').read_bytes()); by={z['block']:z['sha256'] for z in p0['blocks']}
    while promoted!=selected:
        for i in sorted(selected-promoted):
            tag=f'annotations-{i:04d}';q=src/(tag+'.json');p=src/(tag+'.jsonl.zst'); r=dst/q.name;t=dst/p.name
            if r.exists():
                old=json.loads(r.read_bytes())
                if old['signature']!=primary_conf['content_signature'] or old['input_sha256']!=by[i] or s.strong(t)!=old['annotation_sha256']:raise ValueError('primary race check')
                if q.exists():
                    new=json.loads(q.read_bytes())
                    if old['annotation_sha256']!=new['annotation_sha256']:raise ValueError('provisional duplicate outputs left unresolved')
                promoted.add(i);continue
            if not q.exists():continue
            new=json.loads(q.read_bytes())
            if new['signature']!=primary_conf['content_signature'] or new['input_sha256']!=by[i] or s.strong(p)!=new['annotation_sha256']:raise ValueError('parallel worker signature / frame mismatch')
            if (dst/(tag+'.jsonl.part')).exists():continue
            try:os.link(p,t)
            except FileExistsError:
                if s.strong(t)!=new['annotation_sha256']:raise ValueError('different local frame race')
            try:os.link(q,r)
            except FileExistsError:
                if json.loads(r.read_bytes())['annotation_sha256']!=new['annotation_sha256']:raise ValueError('different local receipt race')
            promoted.add(i)
            print(s.dump({'accelerated_primary_block':i,'parallel_promoted':len(promoted),'parallel_assignments':len(selected)}),flush=True)
        if promoted!=selected:time.sleep(3)
    print(s.dump({'finished_parallel_promotions':len(promoted)}))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('primary',type=Path);a.add_argument('source',type=Path);a.add_argument('canonical',type=Path);a.add_argument('ranges');p=a.parse_args()
    run(p.primary,p.source,p.canonical,map(int,p.ranges.split(',')))
