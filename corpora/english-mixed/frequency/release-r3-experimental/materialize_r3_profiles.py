#!/usr/bin/env python3
"""Materialize full R3 profiles from exact R2 profile, small delta, and revised denominators."""
import argparse,csv,hashlib,heapq,json
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
import zstandard as zstd

def dig(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ipm(n,d):return format((Decimal(n)*Decimal(1000000)/Decimal(d)).quantize(Decimal('0.000001'),rounding=ROUND_HALF_EVEN),'f')

def run(baseline,patch,stats,out,r2sha,r3sha):
 assert dig(baseline)==r2sha
 z=json.loads(stats.read_text());D=z['denominators'];chg={}
 with patch.open() as f:
  for t in csv.DictReader(f,delimiter='\t'):
   k=tuple(t[n] for n in ('scope','subcorpus','lemma','upos'))
   assert k not in chg
   o,n,d0,d1=map(int,(t['R2_count'],t['R3_count'],t['R2_D'],t['R3_D']))
   assert o>=0 and n>=0 and o!=n and d1==D[k[0]][k[1]] and ipm(o,d0)==t['R2_ipm'] and ipm(n,d1)==t['R3_ipm']
   chg[k]=[o,n,d0,d1]
 newonly=iter((k,0,d[2]) for k,d in sorted(chg.items()) if d[0]==0)
 def lines(source):
  r=csv.DictReader(source,delimiter='\t');prev=None
  for x in r:
   key=tuple(x[n] for n in ('scope','subcorpus','lemma','upos'));n,d=int(x['count']),int(x['D'])
   assert prev is None or prev<key
   assert n>0 and ipm(n,d)==x['ipm']
   prev=key;yield key,n,d
 used=set();counts={'genre':0,'source':0}
 if out.exists():raise ValueError('do not overwrite existing output')
 t=out.with_name(out.name+'.partial')
 if t.exists():raise ValueError('temp file already exists')
 with zstd.open(baseline,'rt',encoding='utf-8') as src,zstd.open(t,'wt',encoding='utf-8',cctx=zstd.ZstdCompressor(level=10,write_checksum=True)) as dst:
  dst.write('scope\tsubcorpus\tlemma\tupos\tcount\tipm\tD\n')
  last=None
  for k,o,d0 in heapq.merge(lines(src),newonly):
   assert last is None or last<k
   last=k
   if k in chg:
    a,n,b,d=chg[k]; assert (a,b)==(o,d0);used.add(k)
   else:n=o;d=D[k[0]][k[1]]
   if n:
    counts[k[0]]+=1
    dst.write('\t'.join([*k,str(n),ipm(n,d),str(d)])+'\n')
 assert used==set(chg) and counts==z['profile_rows']
 got=dig(t)
 if got!=r3sha:raise ValueError('materialized profile SHA mismatch; verify Zstandard version')
 t.replace(out);print(json.dumps({'R2_baseline_sha256':r2sha,'R3_profile_sha256':got,'exact_delta_rows':len(chg),'reproduced_rows':sum(counts.values()),'no_context_or_position_data_needed':True},sort_keys=True))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('baseline','patch','stats','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--r2sha',required=True);p.add_argument('--r3sha',required=True);a=p.parse_args();run(a.baseline,a.patch,a.stats,a.out,a.r2sha,a.r3sha)
