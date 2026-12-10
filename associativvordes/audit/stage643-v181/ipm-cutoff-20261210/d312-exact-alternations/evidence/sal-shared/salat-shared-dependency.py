"""One exact counterfactual for the six shared SAL donor scopes; no rank edits."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
def H(s):return hashlib.sha256(s.encode()).hexdigest()
M='stage643:model:sal:de:prefix:direction:in'
rm,=db.execute('select payload from model where id=?',(M,)).fetchone()
B=[(i,lo,hi,bool(t)) for i,lo,hi,t in db.execute('select membership_id,F_lower,F_upper,typed_frequency from binding where model_id=? order by membership_id',(M,))]
fmax=max(x[1] for x in B)
refs=('Buchstabensalat','Kabelsalat','Salatbar','Waldorfsalat','Wortsalat')
out=[]
for ref in refs:
 ref+='\tnoun'
 for cid,p in db.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.language')='de' and json_extract(payload,'$.reference')=?", (ref,)):
  j=json.loads(p);assert j['family']=='et11:family:sal'
  for k,s in enumerate(j['slots']):
   assert s['status']=='undecided' and not s['holds']
   assert db.execute('select exact_whole_slot_status from stage643_v311_effective_scope_formation where census_id=? and source_slot=?',(cid,k)).fetchone()==('undecided',)
   refs2={}
   for t,p2 in db.execute('select rank_table,payload from stage643_current_recorded_pool where model=? order by rank_table',(M,)):
    q=json.loads(p2);matches=[a for a in q['recorded_competitors'] if a[1]==ref]
    if matches:
     hi=max(a[-1] for a in matches)
     refs2[t]={'SHA':H(p2),'original_typed_rows':matches,'recorded_cap':hi,
       'cannot_be_selected_with_known_member_floor_only':bool(hi<fmax)}
    else:refs2[t]={'SHA':H(p2),'no_exact_reference_bound':True}
   out.append(dict(census_id=cid,census_SHA=H(p),family=j['family'],ref=ref,scope=k,source=s['source'],gloss=s['glosses'],demonstrated_ranking_facts=refs2,source_role_locks=j['all_prior_source_roles']))
assert len(out)==6
print(json.dumps(dict(records=out,shared_dependency='recipient German Salat route: prove which earlier formative survives in its same lexical sense; one donor proof may inform all six exact compounds, not six separate origins',
 active_model=M,model_SHA=H(rm),active_constituents=B,confirmed_lower_for_at_least_one_member=fmax,
 hold_route_1='salare → salata → Salat; do not assume an attested in- event',
 hold_route_2='insalare → insalata with dialectal salata; consistency with active in-model does not prove transmission',
 same_result_not_certified=True,source_links=['https://www.duden.de/rechtschreibung/Salat','https://lautwandel.de/lemma/salat/pfeifer_etym'],
 pruned=0,admitted=0,frequency_changed=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
