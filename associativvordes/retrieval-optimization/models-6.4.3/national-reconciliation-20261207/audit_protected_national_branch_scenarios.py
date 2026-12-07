#!/usr/bin/env python3
"""Compute local sensitivity of protected historical branches, without admitting anything."""
import argparse,gzip,hashlib,json,math
from collections import defaultdict,Counter
from pathlib import Path
from reconcile_national_formation import canon,digest,require
TARGET={'historical_alternatives_not_resolved','archive_identity_mismatch_no_active_model'}
def rows(f):
 for b in gzip.open(f,'rb'):
  yield json.loads(b),hashlib.sha256(b.rstrip(b'\n')).hexdigest()
def audit(root,out):
 vals={}; case_slugs=set(); signatures=defaultdict(set); input_hash={}
 for l in ('less','cond'):
  p=root/l
  def f(k):return p/(l+'-'+k+'.jsonl.gz')
  m={z['model']:(z,h) for z,h in rows(f('model-census'))}
  ranks=defaultdict(list)
  for z,h in rows(f('exact-recorded-competition')):ranks[z['model']].append((z,h))
  a={}
  for z,h in rows(f('residual-scope-coverage')):
   q=z['payload'];s=q['status'];scope=q['scope']
   if s not in TARGET:continue
   case_slugs.add(scope)
   y=q['evidence']['direct_model_review']['record']
   require(y['membership_unchanged'] and y['source_IPM_unchanged'] and y['protected'] and q['locked'],'must not perturb protected frequency')
   f0=y['F']
   require(len(f0)==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in f0) and 0<=f0[0]<=f0[1]<=100,'invalid hypothetical interval')
   alternatives=q.get('models') or [None]
   signatures[l].add((scope,tuple(alternatives),tuple(f0)))
   ss=[]
   for model in alternatives:
    if model is None or model.startswith('counterfactual:') or model not in m:
     ss.append(dict(model=model,decision='no_admitted_model_created_or_scope_mapped',hypothetical_only=True));continue
    alive,mh=m[model]; existing=ranks[model]
    require(alive['family']==y['family'] and alive['language']==y['language'],'counterfactual crossed root or language')
    threshold_values={v['confirmed_F_floor'] for v,_ in existing}
    require(len(threshold_values)<=1,'current comparator floor inconsistent')
    documented=[tuple(b) for b in alive['current_documented_F_intervals'].values()]
    floor=max((v[0] for v in documented),default=None)
    if threshold_values:require(next(iter(threshold_values)) is None or next(iter(threshold_values)) in {x[0] for x in documented},'active floor has no source')
    nonself=[q['current_F_upper'] for q,_ in existing if q['ref']!=scope]
    adverse=max([b[1] for b in documented]+nonself,default=None)
    if floor is not None and f0[1]<floor:
     d='strictly_below_current_documented_floor_under_this_branch'
    elif adverse is not None and f0[0]>adverse:
     d='counterfactual_lower_exceeds_recorded_bounds_but_not_admitted'
    else:
     d='could_affect_recorded_order_or_no_verified_floor'
    ss.append(dict(model=model,decision=d,dominance_floor=floor,max_other_upper=adverse,current_strict_finite_representative=alive['strict_recorded_pool_representative'],
         candidate_current_comparisons=[dict(ordinal=x['rank_ordinal'],exact_record_sha256=g,recorded_F_upper=x['current_F_upper']) for x,g in existing if x['ref']==scope],
         model_census_sha256=mh,same_exact_scope_guarded=True,unchanged_index_and_frequency=True))
   a[scope]=dict(scope=scope,word=q['word'],source_ledger_row_sha256=h,mandatory_hold=q['locked'],
       family=y['family'],language=q['language'],protected_reason=y['reason'],historical_sense=y['sense'],preferred_working_hypothesis=q.get('preferred'),
       saved_historical_F_envelope_not_verified_new_frequency=f0,scenarios=ss,read_only=True,no_associative_strength_or_production_action=True)
  vals[l]=a
  input_hash[l]={k:digest(f(k)) for k in ('residual-scope-coverage','model-census','exact-recorded-competition')}
 require(signatures['less']==signatures['cond'] and len(case_slugs)==8,'missing or changed protected cases')
 out.mkdir(parents=True,exist_ok=True)
 d=dict(inputs=input_hash,exact_protected_cases=len(case_slugs),projection_details={l:[r for _,r in sorted(v.items())] for l,v in vals.items()},
        no_lexeme_or_model_created=True,global_certificate_or_methodology_inferred=False)
 (out/'protected-local-model-counterfactuals.json').write_text(canon(d)+'\n')
 print(canon(Counter(x['decision'] for a in vals.values() for z in a.values() for x in z['scenarios'])))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('handoff','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();audit(a.handoff,a.out)
