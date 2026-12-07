#!/usr/bin/env python3
"""Compute strict, sufficient category-level evidence cutoffs for each current
challenger. No new observations and no stopping certificate when coverage is open.
Intervals are retained; ceilings are diagnostic, not assigned IPMs.
"""
import collections as C, json, math, sqlite3, sys, zipfile
from pathlib import Path
from full_scan import sha,canon,gzread,gzwrite,WEIGHTS
from resolve_head_ipm import require

def score(x):return 100.0 if x is None else min(100.,100*math.log1p(x)/math.log(301))
def requirements(cfg,ipm,floor):
 cats=C.defaultdict(list)
 for s,z in sorted(ipm.items()):cats[cfg[s]['category']].append((s,z))
 total=sum(WEIGHTS[k] for k in cats);weights={k:WEIGHTS[k]/total for k in cats}
 f={k:score(None if any(z[1] is None for s,z in v) else math.fsum(z[1] for s,z in v)/len(v)) for k,v in cats.items()}
 out=[]
 for k,v in sorted(cats.items()):
  fixed=math.fsum(weights[j]*f[j] for j in f if j!=k);limit=(floor-fixed)/weights[k]
  if limit<=0 or limit>100:continue
  cap=math.expm1(limit/100*math.log(301))*len(v)
  # Equality is never sufficient. Report strict inequality on the category sum.
  if math.fsum(z[0] for _,z in v)>=cap:continue
  if all(z[1] is not None for _,z in v) and math.fsum(z[1] for _,z in v)<cap:continue
  unknown=[s for s,z in v if z[1] is None or z[1]!=z[0]]
  if not unknown:continue
  fixed_source=math.fsum(z[1] for s,z in v if s not in unknown)
  out.append(dict(category=k,source_intervals={s:z for s,z in v},sources_requiring_evidence=unknown,strict_sum_IPM_below=cap,strict_sum_variable_IPM_below=cap-fixed_source,other_category_F_upper_contribution=fixed,proof_scope='sufficient_with_other_category_upper_bounds_fixed_no_equality'))
 return out

def run(index,external,statuses,archive,out):
 c=sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True);cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};lex={i:json.loads(p) for i,p in c.execute('select id,payload from ipm_lexeme')};ranks={m:json.loads(p) for m,p in c.execute('select model,payload from stage643_model_rank')};scopes={s:i for s,i in c.execute('select id,lexeme_id from membership')};ext={(x['language'],x['word']):x for x in gzread(external)}
 with zipfile.ZipFile(archive) as z:
  require(sha(archive)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','etalon archive lock');held={json.loads(x)['id'] for x in z.open('projections/internal_validation/families.jsonl')}
  fs={json.loads(x)['id']:json.loads(x) for x in z.open('projections/development/families.jsonl')};elements={json.loads(x)['id']:json.loads(x) for x in z.open('projections/development/elements.jsonl')}
 pos_proofs={(m,k,n):json.loads(p) for m,k,n,p in c.execute("select model,kind,ordinal,payload from stage643_external_POS_frontier_bound where rank_table='stage643_model_rank'")}
 out.mkdir(exist_ok=False,parents=True);rows=[];buckets=C.defaultdict(list);stats=C.Counter()
 for q in gzread(statuses):
  m=q['model'];r=ranks[m];l=q['language'];family=q['family'];floor=q['documented_floor']
  if family in held:continue
  poss=set(r['possible_documented_representatives']);doc=[v for v in r['documented_candidates'] if v['lexeme'] in poss];best=[v['lexeme'] for v in doc if v['F'][0]==floor];targets=[]
  # Only alternate possible representatives, compared with the current highest lower bound.
  for v in doc:
   if v['lexeme'] in best:continue
   z=lex[v['lexeme']];targets.append(('documented',v['lexeme'],z['word'],z['IPM'],v['F'][1]))
  for kind,ref,_,u in q['unbounded_or_overlapping_recorded_competitors']:
   if kind=='internal' and ref in scopes:
    z=lex[scopes[ref]];targets.append((kind,ref,z['word'],z['IPM'],u))
   elif kind=='external':
    z=ext[l,ref.split('\t',1)[0]];proofs=[p['evidence'] for (mid,k,n),p in pos_proofs.items() if mid==m and k.startswith('external_') and p['new'][0]==ref];z=min(proofs,key=lambda x:x['F_upper']) if proofs else z;targets.append((kind,ref,z['word'],z['IPM'],u))
   else:stats['prior_or_unresolved_identity_requires_review']+=1
  for kind,ref,word,ipm,hi in targets:
   z=requirements(cfg,ipm,floor);stats['challenge_rows']+=1;stats['with_sufficient_single_category_route']+=bool(z)
   rows.append(dict(model=m,family=family,language=l,kind=kind,reference=ref,word=word,best_lower_bound_lexemes=best,strict_F_target=floor,current_F_upper=hi,sufficient_category_routes=z,additional_membership_or_coverage_review_may_be_required=True))
  # A is not supplied in this frequency-only snapshot. For reported roots only,
  # derive a conditional P envelope; do not certify normative element kinds.
  if doc:
   fhi=max(v['F'][1] for v in doc);fh=max([fhi]+[v[-1] for v in q['recorded_competitors']]);buckets[family,l].append(dict(model=m,possible_documented_representatives=sorted(poss),A_interval=[0,100],P_documented_interval=[0,fhi],P_recorded_competitor_envelope=[0,fh],coverage_complete=False))
 summary=[]
 for (f,l),rs in sorted(buckets.items()):
  el=elements.get(fs.get(f,{}).get('element_id'),{});kind=el.get('kind');reported=el.get('reported_kind');root=kind=='root' or kind is None and reported=='root';# no tie-breaking, no A point values
  summary.append(dict(family=f,language=l,kind=kind,reported_kind=reported,root_P_diagnostic_applicable=root,models=rs if root else [],recorded_models=len(rs),possible_model_count=len(rs) if root else None,documented_five_model_cap_nonbinding=len(rs)<=5 if root else None,certified_sample=None,blockers=['association_strength_missing','candidate_coverage_not_certified']+(['normative_kind_not_independently_resolved'] if kind is None else [])))
 gzwrite(out/'decisive-source-thresholds.jsonl.gz',rows);gzwrite(out/'family-language-P-envelopes.jsonl.gz',summary)
 r=dict(index_sha256=sha(index),stats=dict(stats),family_language_buckets=len(summary),reported_root_buckets=sum(x['root_P_diagnostic_applicable'] for x in summary),root_buckets_with_at_most_five_documented_models=sum(x['documented_five_model_cap_nonbinding'] is True for x in summary),certified_samples=0,A_assigned=0,IPM_assigned=0,global_certified=False,stage_completed=False,outputs={p.name:sha(p) for p in sorted(out.iterdir())});(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r));c.close()
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
