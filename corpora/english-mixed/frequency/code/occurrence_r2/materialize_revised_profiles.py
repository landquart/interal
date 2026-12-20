#!/usr/bin/env python3
"""Rebuild the complete R2 genre/source IPM profile from the public R1 profile plus R2 delta."""
import argparse,csv,hashlib,os
from pathlib import Path
import zstandard as zstd
FIELDS=('scope','subcorpus','lemma','upos','count','ipm','D')

def materialize(old,delta,out,expected):
 c={}
 with delta.open() as fp:
   for r in csv.DictReader(fp,delimiter='\t'):
     k=tuple(r[t] for t in FIELDS[:4]);assert k not in c;c[k]=r
 discard=0;edits=0;writes=0;t=out.with_suffix('.part');zz=zstd.ZstdCompressor(level=10,write_checksum=True);
 ordered=iter(sorted(c));wanted=next(ordered,None)
 with zstd.open(old,'rt',encoding='utf-8') as fp,zstd.open(t,'wt',encoding='utf-8',cctx=zz) as wr:
  x=csv.DictReader(fp,delimiter='\t');assert tuple(x.fieldnames)==FIELDS;wr.write('\t'.join(FIELDS)+'\n')
  def step(key,prior=None):
    nonlocal discard,edits,writes
    d=c[key];n=int(d['revised_count']);p=int(d['baseline_count']);D=d['denominator']
    if prior is None:assert p==0
    else:assert [prior['count'],prior['ipm'],prior['D']]==[d['baseline_count'],d['baseline_ipm'],D] and p>0
    if n:wr.write('\t'.join((*key,d['revised_count'],d['revised_ipm'],D))+'\n');writes+=1
    else:discard+=1
    edits+=1
  last=None
  for r in x:
    k=tuple(r[f] for f in FIELDS[:4]);assert last is None or k>last;last=k
    while wanted is not None and wanted<k:step(wanted);wanted=next(ordered,None)
    if wanted==k:step(k,r);wanted=next(ordered,None)
    else:wr.write('\t'.join(r[f] for f in FIELDS)+'\n');writes+=1
  while wanted is not None:step(wanted);wanted=next(ordered,None)
 assert edits==len(c)
 with t.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 if h!=expected:raise ValueError((h,expected))
 t.replace(out);print(f'{{"public_R1_plus_R2_delta_reproduces_complete_R2_zstd_bytes":true,"profile_rows":{writes},"dropped_zero_rows":{discard},"patched_profile_rows":{edits},"sha256":"{h}"}}')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('delta',type=Path);p.add_argument('output',type=Path);p.add_argument('expected_sha256');q=p.parse_args();materialize(q.baseline,q.delta,q.output,q.expected_sha256)
