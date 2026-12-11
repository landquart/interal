"""Deduplicated documentary queue, not membership or frequency classification."""
import argparse,collections,hashlib,json,math,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('checkpoint', type=Path)
p.add_argument('effective_view')
a=p.parse_args()
assert a.effective_view.startswith('stage643_v') and a.effective_view.endswith('_effective_scope_formation')
assert a.effective_view[len('stage643_v'):].split('_',1)[0].isdigit()
db=sqlite3.connect(a.checkpoint.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(x.encode()).hexdigest()
ranks={}
for model,rt,s in db.execute("SELECT model,rank_table,payload FROM stage643_current_recorded_pool"):
    x=json.loads(s)
    if x['language'] in ('en','de','ru'):
        ranks.setdefault(model,{})[rt]=x
counts=collections.Counter()
cohorts=collections.defaultdict(list)
denoms=collections.Counter()
ids=set()
for cid,ord,ref,original,overlay,new_model,census in db.execute(f'''
 WITH effective AS MATERIALIZED (SELECT * FROM "{a.effective_view}")
 select c.census_id,c.source_slot,c.reference,c.original_slot,c.development_overlay,c.exact_whole_slot_model,p.payload
 from effective c join stage643_v181_reconciled_census p on p.id=c.census_id where json_extract(p.payload,'$.language') in ('en','de','ru')
 order by c.census_id,c.source_slot'''):
 j,s=json.loads(census),json.loads(original)
 lang,fam=j['language'],j['family']
 sc=s.get('source')
 if s['status']!='undecided':
    denoms[lang,'original:'+s['status']]+=1
    continue
 assert sc and not s['holds']
 if overlay and (d:=json.loads(overlay)['disposition']) in ('documented_deformed_root_from_target_family','documented_different_branch_from_target_family','documented_orthographic_alias_of_existing_lexeme','documented_literal_source_cross_reference_no_independent_sense'):
    denoms[lang,d]+=1
    continue
 if new_model:
    denoms[lang,'whole_exact_documentary_resolution']+=1
    continue
 status=({'documentary_lineage_without_registered_model':'documented_lineage_model_unregistered',
          'documented_historical_scope_boundary':'documentary_boundary_needed'}.get(json.loads(overlay)['disposition'],'bounded_subreading_only')
         if overlay else 'unresolved')
 denoms[lang,status]+=1
 key=(lang,fam,ref,*sc[:4])
 assert key not in ids, key
 ids.add(key)
 ve=s.get('v156_structural_model')
 cf=s.get('conditional_formation') or {}
 possible={k for k in (ve,cf.get('model'),cf.get('proposed_model'),j.get('whole_typed_model')) if isinstance(k,str) and k in ranks}
 possible|={x.get('model') for x in cf.get('anchors',[]) if x.get('model') in ranks}
 competitors={}
 for model in sorted(possible):
    for rt,v in ranks[model].items():
        same=[e for e in v['recorded_competitors'] if e[1]==ref]
        cap=max((e[-1] for e in same),default=None)
        leader=v['strict_recorded_representative'];floor=v['representative_F_lower']
        flag='already_open' if not leader else ('cannot_exceed_recorded_floor_with_existing_bound' if floor is not None and cap is not None and cap<floor else 'may_change_or_insufficient_data')
        competitors.setdefault(model,{})[rt]=dict(typed_edges=same,representative=leader,F_lower=floor,recorded_impact=flag)
 reason=('scope_residual_after_bounded_subreading' if overlay else
         'exact_national_formative_or_sense_requires_documentary_check' if possible else 'no_model_chain_yet')
 weights=4 if possible else (1 if overlay else 2)
 if any(z['recorded_impact']=='may_change_or_insufficient_data' for v in competitors.values() for z in v.values()):weights+=2
 row=dict(census_id=cid,source=sc,source_slot=ord,ref=ref,gloss=s['glosses'],reason=reason,documentary_hint_only=sorted(possible),recorded_impacts=competitors,prior_census_sha256=H(census),baseline_unadmitted_scope=True,
          top_five_impact_not_established=True,priority_score=weights)
 cohorts[(lang,fam)].append(row)
 counts[lang]+=1
arr=[dict(language=l,family=f,distinct_exact_slots=len(vals),distinct_head_POS=len({x['ref'] for x in vals}),priority_score=sum([x['priority_score'] for x in vals]),rows=sorted(vals,key=lambda x:(-x['priority_score'],x['ref'],x['source_slot'],x['census_id']))) for (l,f),vals in cohorts.items()]
arr.sort(key=lambda c:(-c['priority_score'],-c['distinct_exact_slots'],c['language'],c['family']))
out=dict(basis=a.effective_view,exact_unresolved_scope_counts=counts,scope_status_counts={l+':'+s:n for (l,s),n in sorted(denoms.items())},production_changed=False,global_certified=False,cohorts=arr)
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))

