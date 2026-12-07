#!/usr/bin/env python3
"""Prioritize exact near-finish recorded-pool comparisons without certifying a rank."""
import argparse,collections,gzip,json,hashlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
LANG={'en','de','ru'}
def run(h,out):
 stats=collections.Counter(); bundle={}; src={}
 for lane in ('less','cond'):
  p=h/lane;q=p/f'{lane}-model-census.jsonl.gz';g=p/f'{lane}-exact-recorded-competition.jsonl.gz'
  receipt=json.loads((p/f'{lane}-receipt.json').read_bytes());d0={r['file']:r['sha256']for r in receipt['outputs']}
  for f in (q,g):require(digest(f)==d0[f.name],'unversioned ranking census not accepted')
  src[lane]=(receipt['database_sha256'],d0[q.name],d0[g.name])
  models={x['model']:x for x in map(json.loads,gzip.open(q,'rb'))};rows=collections.defaultdict(list)
  for i,b in enumerate(gzip.open(g,'rb'),1):
   x=json.loads(b);require(x['lane']==lane,'comparison export lane drift')
   rows[x['model']].append((i,b,x))
  for m,y in sorted(models.items()):
   if y['current_status']!='recorded_competitor_not_strictly_bounded':continue
   cand=y['documented_representative'];l=y['language']
   if not cand or l not in LANG:continue
   r=rows[m]
   outside=[(i,b,z)for i,b,z in r if z['comparator_can_affect_representative']]
   if len(outside)!=1:continue
   i,b,z=outside[0];floor=z['confirmed_F_floor']
   require(floor is not None and not y['strict_recorded_pool_representative'] and not y['global_certified']and y['records_still_open']==1,
    'not an actual single live priority blocker')
   require(y['current_documented_F_intervals'][cand][0]==floor and z['current_F_upper']>=floor and all(g['current_F_upper']<floor for j,b0,g in r if j!=i),
    'existing confirmed interval does not establish one exact live blocker')
   mode='independent_exact_source_F_upper_strictly_below_current_incumbent' if floor>0 else 'literal_eligibility_identity_or_a_positive_incumbent_source_needed'
   stats[lane,l,mode]+=1
   key=l,m,z['kind'],z['ref']
   b0=bundle.setdefault(key,dict(language=l,model=m,kind=z['kind'],reference=z['ref'],separate_lane_witnesses=[]))
   b0['separate_lane_witnesses'].append(dict(lane=lane,exact_rank_export_sha256=d0[g.name],exact_pool_sha256=z['pool_sha256'],exact_rank_export_line=i,exact_rank_row_sha256=sha(b),
       exact_rank_ordinal=z['rank_ordinal'],retained_original_exact_comparison=z,rank_target=cand,
       strict_gap=z['current_F_upper']-floor,proof_that_could_resolve=mode,global_completeness_claim=False))
 results=[]
 for k,z in sorted(bundle.items(),key=lambda z:repr(z[0])):
  p=z['separate_lane_witnesses']
  rr=[x['strict_gap']for x in p if x['proof_that_could_resolve'].startswith('independent')]
  results.append(dict(z,priority=[min(rr)if rr else 101,-len(p)],no_frequency_or_admission_or_rank_mutations=True))
 results.sort(key=lambda z:(z['priority'],z['language'],z['model'],z['kind'],z['reference']or''))
 out.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in results).encode(),mtime=0))
 return dict(counts=[[*k,v]for k,v in sorted(stats.items())],unique_model_competitor_routing_groups=len(results),input_fingerprints=src,
    lookup_sha256=digest(out),recorded_pool_only_and_not_global_certification=True,zero_incumbent_F_requires_other_evidence=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('handoff',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 print(canon(run(a.handoff,a.out)))
