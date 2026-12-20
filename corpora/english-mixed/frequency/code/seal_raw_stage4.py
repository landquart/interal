#!/usr/bin/env python3
"""Seal raw Stage 4 (working primary layout) independently after retiring the duplicate provisional audit."""
import argparse,collections,json,time
from pathlib import Path
import stage1_build as base
from persistent_checkpoint import certify_annotations,link_or_copy

def run(inp,src,legacy,out):
    inputs=out/'inputs';ann=out/'annotations'; out.mkdir(parents=True,exist_ok=True)
    view=out/'LATEST.json'; old=json.loads((legacy/'LATEST.json').read_bytes())['blocks']
    identity=link_or_copy(src/'engine-lock.json',ann/'engine-lock.json')
    e=json.loads((ann/'engine-lock.json').read_bytes())
    lock=link_or_copy(inp/'clean-manifest.json',inputs/'clean-manifest.json',e['clean_manifest_sha256'])
    m=json.loads((inputs/'clean-manifest.json').read_bytes());want={b['block']:b for b in m['blocks']}
    known=json.loads(view.read_bytes())['blocks'] if view.exists() else {}
    while True:
        n=0
        for p in sorted(src.glob('annotations-*.json')):
            j=json.loads(p.read_bytes());b=j['block'];k=str(b)
            if k in known:continue
            if j['signature']!=e['content_signature'] or j['input_sha256']!=want[b]['sha256']:raise ValueError('incompatible sealed base')
            a=src/f'annotations-{b:04d}.jsonl.zst'
            frame=link_or_copy(a,ann/a.name,j['annotation_sha256'])
            fresh=link_or_copy(p,ann/p.name)
            link_or_copy(inp/want[b]['filename'],inputs/want[b]['filename'],want[b]['sha256'])
            if k not in old or old[k]['annotation']!=frame or old[k]['annotation_receipt']!=fresh:
                certify_annotations(ann/a.name,j)
            known[k]={'annotation_sha256':frame,'annotation_manifest_sha256':fresh,'input_sha256':j['input_sha256'],
                      'docs':j['have_docs'],'tokens':j['annotated_tokens'],'words':j['preliminary_words']}
            n+=1
        if n:
            totals={k:sum(z[k] for z in known.values()) for k in ('docs','tokens','words')}
            out0={'scope':'Private Stage 4 frames, sealed without copying storage on the durable volume. Final canonical Stage 5 has its separate checkpoint.',
                  'verified_blocks':len(known),'raw_input_manifest_sha256':lock,'engine_lock_sha256':identity,'totals':totals,'blocks':known}
            base.put_json(view,out0);print(base.dump({'new_raw_blocks':n,'sealed_raw_blocks':len(known),'receipt_sha256':base.strong(view),**totals}),flush=True)
        if len(known)==len(m['blocks']):return
        time.sleep(20)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for key in ('input','annotations','legacy','out'):a.add_argument('--'+key,type=Path,required=True)
    x=a.parse_args();run(x.input,x.annotations,x.legacy,x.out)

