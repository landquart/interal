"""Find already documented same-source lexical readings in separate families without automatic copy."""
import collections,json,sqlite3,sys
from pathlib import Path
src,view=sys.argv[1:]
assert view.startswith('stage643_v') and view.endswith('_effective_scope_formation')
assert view.split('_')[1][1:].isdigit()
c=sqlite3.connect(Path(src).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
rows=collections.defaultdict(list)
for i,n,ref,original,actual,m,p in c.execute(f"""select e.census_id,e.source_slot,e.reference,e.original_slot,e.exact_whole_slot_status,e.exact_whole_slot_model,c.payload
 from {view} e join stage643_v181_reconciled_census c on c.id=e.census_id"""):
 s=json.loads(original); a=json.loads(p)
 if a.get('language') not in ('en','de','ru') or not s.get('source'):continue
 rows[(a['language'],ref,tuple(s['source']),tuple(s['glosses']))].append((a['family'],i,n,m,actual))
out=[]
for k,vs in rows.items():
 for v in vs:
  if v[-1]!='undecided':continue
  corroboration=[w for w in vs if w[0]!=v[0] and w[3] is not None and w[-1]=='documented_formation_admission_separate']
  if corroboration:
   out.append(dict(language=k[0],reference=k[1],source=k[2],frozen_gloss=k[3],pending=v,documented_in_other_family=sorted(corroboration),
                   exact_target_family_first_element_unproved=True))
print(json.dumps(dict(parent_view=view,independent_gated=sorted(out,key=lambda a:(a['language'],a['reference'],a['pending'])),mutations=0,reason='same exact native reading proves identity only; model is defined relative to the target family'),ensure_ascii=False,sort_keys=True,indent=2))
