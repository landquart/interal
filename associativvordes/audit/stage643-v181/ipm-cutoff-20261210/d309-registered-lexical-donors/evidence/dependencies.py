"""Summarize exact remaining source dependencies without admitting or pruning any."""
import collections,json,subprocess,sys
from pathlib import Path
src,view=sys.argv[1:]
q=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name('prioritize.py')),src,view]))
out=[]; totals=collections.Counter()
for c in q['cohorts']:
 reasons=collections.Counter(); strict=[]; uncertain=[]; untested=[]; deps=collections.defaultdict(list)
 for r in c['rows']:
  key=[r['census_id'],r['source_slot'],*r['source'][:4]]
  reasons[r['reason']]+=1
  for m in r['documentary_hint_only']:
   deps[m].append(key)
  observed=[]; ok=True
  for model,rr in sorted(r['recorded_impacts'].items()):
   for projection,d in sorted(rr.items()):
    edges=d['typed_edges']; lo=d['F_lower']
    hi=max((e[-1] for e in edges),default=None)
    flags=bool(d['representative']) and lo is not None and hi is not None and hi<lo
    if not flags: ok=False
    observed.append(dict(model=model,projection=projection,lower=lo,upper=hi,strict_recorded_only=flags))
  if not observed:
   untested.append(key)
  elif ok:
   strict.append([key,observed])
  else:
   uncertain.append([key,observed])
 n=c['distinct_exact_slots']
 assert n==sum(reasons.values())==len(strict)+len(uncertain)+len(untested)
 l=c['language']; totals[l,'strict_recorded_model_hints_only']+=len(strict);totals[l,'unresolved_recorded_projection']+=len(uncertain);totals[l,'no_recorded_model_comparison']+=len(untested)
 out.append(dict(language=l,family=c['family'],exact_pending_count=n,reasons=dict(reasons),shared_model_hints=dict(deps),strict_recorded_only=strict,uncertain_recorded=uncertain,without_recorded_comparison=untested))
assert sum(totals.values())==sum(q['exact_unresolved_scope_counts'].values())
print(json.dumps(dict(parent_view=view,scope_counts=q['exact_unresolved_scope_counts'],projection_counts={x+':'+y:n for (x,y),n in totals.items()},cohorts=out,top_five_certified=False,pruning_applied=False,membership_admitted=False),ensure_ascii=False,sort_keys=True,indent=2))
