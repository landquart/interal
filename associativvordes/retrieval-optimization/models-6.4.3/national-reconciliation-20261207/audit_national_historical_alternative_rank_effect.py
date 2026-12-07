#!/usr/bin/env python3
"""Prove only local model-rank invariance under exactly recorded alternative routes.

Never converts working preferences into historical evidence, creates a new model,
adds validation data or recomputes P. Protected archive authority is unchanged.
"""
import argparse,collections,gzip,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
def stream(p):return map(json.loads,gzip.open(p,'rb'))
def run(n,stage,out):
 rows=[];receipts={}
 for lane in ('less','cond'):
  p=n/f'active-handoff-v{stage}'/lane
  ds={k:p/f'{lane}-{k}.jsonl.gz'for k in ('residual-scope-coverage','model-census','exact-recorded-competition')}
  declared=json.loads((p/f'{lane}-receipt.json').read_bytes()); declared_sha={g['file']:g['sha256']for g in declared['outputs']}
  for q in ds.values():require(digest(q)==declared_sha[q.name],'archive/rank evidence not bound to active output')
  pairs=collections.defaultdict(list);mod={x['model']:x for x in stream(ds['model-census'])}
  for q in stream(ds['exact-recorded-competition']):pairs[q['model']].append(q)
  root=list(stream(ds['residual-scope-coverage']));require(len(root)==36,'same original residual corpus required')
  tally=collections.Counter()
  for row in root:
   x=row['payload'];scope=row['id'];d=x.get('evidence',{}).get('direct_model_review',{}).get('record',{})
   choices=d.get('retained_model_choices',[])
   if not choices:continue
   require(d['scope']==scope and d['membership_unchanged'] and d['source_IPM_unchanged'] and d['protected'],'alternative improperly expanded to an active change')
   bound=d['F']; lex=d['lexeme']; actions=[]
   for m in choices:
    if m is None:st='nonmodel_route_cannot_certify_any_other_model';vw=None
    elif m not in mod:st=('counterfactual_not_a_current_canonical_model' if m.startswith('counterfactual:') else 'exact_route_model_id_not_found_no_alias_inferred');vw=None
    else:
     y=mod[m];w=y['strict_recorded_pool_representative'];lf=y['current_documented_F_intervals'].get(w,[None,None])[0]
     old=y['current_documented_F_intervals'].get(lex)
     if not w or lf is None:
      st='no_current_strict_local_incumbent_to_prove_invariance'
     elif w==lex:
      st='alternative_can_remove_the_current_incumbent'
     elif bound[1]>=lf:
      st='candidate_upper_not_strictly_below_current_incumbent_lower'
     else:
      require(all(z['current_F_upper']<lf and z['confirmed_F_floor']==lf for z in pairs[m]),'claimed same-pool winner lacks strict recorded inequalities')
      st='cannot_change_current_strict_incumbent_in_this_existing_model_only'
     vw=dict(incumbent=w,confirmed_F_lower=lf,archival_lexeme_F_if_already_admitted=old,neither_admission_nor_global_certification=True)
    actions.append(dict(model=m,disposition=st,exact_lane_current_model_witness=vw));tally[st]+=1
   rows.append(dict(lane=lane,scope=scope,lexeme=lex,correlated_group=d.get('correlated_group'),unchanged_interval=bound,
        preserve_historical_alternatives=True,keep_archival_authority_unchanged=True,per_existing_model_rank_impact_only=actions,
        no_rank_p_or_member_mutation=True))
  receipts[lane]=dict(counts=dict(tally),input_hashes=declared_sha,pinned_source_db=declared['database_sha256'])
 out.write_text(''.join(canon(x)+'\n'for x in rows))
 print(canon(dict(rows=len(rows),receipt_sha256=digest(out),lanes=receipts,no_declared_global_acceptance=True)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('national',type=Path);p.add_argument('version',type=int);p.add_argument('out',type=Path);a=p.parse_args()
 run(a.national,a.version,a.out)
