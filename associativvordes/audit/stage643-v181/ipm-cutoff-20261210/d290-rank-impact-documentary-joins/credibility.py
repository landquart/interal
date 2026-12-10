"""Rejoin exact two documentary readings with prior full-head bounds, not frequency points."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('view');a=p.parse_args()
assert a.view in {'stage643_v288_effective_scope_formation','stage643_v289_effective_scope_formation'}
c=sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,args):
 z,=c.execute('select payload from '+t+' where '+q,args).fetchone();return json.loads(z),hashlib.sha256(z.encode()).hexdigest()
M='stage643:model:cred:en:latin-pivot:credibilis'; key='incredibility\tnoun'
rows=c.execute(f'SELECT census_id,source_slot,development_overlay FROM {a.view} WHERE reference=? AND development_overlay IS NOT NULL ORDER BY source_slot',(key,)).fetchall()
assert [j for i,j,z in rows]==[0,1] and len(set(i for i,j,z in rows))==1
w,wh=p('stage643_v181_reconciled_census','id=?',(rows[0][0],))
assert len(w['slots'])==2
ev=[]
for i,j,z in rows:
 v=json.loads(z)
 assert v['proposed_model']==M and v['source']==w['slots'][j]['source'] and v['raw_glosses']==w['slots'][j]['glosses']
 assert not v['membership_admitted'] and not v['frequency_changed'] and not v['rank_changed']
 ev.append(dict(census=i,source_slot=j,source=v['source'],overlay_sha256=hashlib.sha256(z.encode()).hexdigest()))
out=[]
for target in ('stage643_model_rank','stage643_working_rank'):
 t='stage643_exact_national_recorded_rosters_d282'
 b,bh=p(t,'rank_table=? AND model=?',(target,M))
 q,qh=p('stage643_current_recorded_pool','rank_table=? AND model=?',(target,M))
 r,rh=p(target,'model=?',(M,))
 strict=q['strict_recorded_representative']; floor=q['representative_F_lower']
 assert strict==r['strict_representative_within_documented_and_recorded_residual_pool']==b['winner']=='et11:lexeme:3143'
 assert floor==b['F_lower']==55.31032132680324 and not q['global_certified'] and not q['coverage_complete']
 assert b['new_edges']==q['recorded_competitors'] and not q['unbounded_or_overlapping_recorded_competitors']
 other='incredibility'
 v0,v1=[b['source_proofs'][x] for x in (key,other)]
 assert v0['bounded_full_spelling_including_all_POS'] and v1['bounded_full_spelling_including_all_POS']
 assert v0['frequencies']==v1['frequencies'] and v0['exact_metadata']==v1['exact_metadata']
 assert [j['source'] for j in v0['exact_metadata']['all_slots']]==[j['source'] for j in w['slots']]
 f=v0['frequencies']['F_max']
 assert f==43.37583081528526 and f<floor
 assert all(j['source']==w['slots'][j['source_slot']]['source'] for j in ev)
 out.append(dict(projection=target,census_sha256=wh,exact_overlay_evidence=ev,old_full_head_bound_F=f,current_leader_floor_F=floor,
                 exact_approved_source_envelopes=v0['frequencies']['native_bounds'],existing_pool_SHA=qh,existing_rank_SHA=rh,exact_old_proof_SHA=bh,
                 interpretation='Both newly documented readings were already covered by one strict whole-head upper bound; deduplicate the spelling budget, never divide or copy it to a sense.',
                 representative_stable_under_exact_two_new_source_formation_scopes=True,complete_global_competitor_coverage=False,
                 no_admission_no_frequency_no_source_mutation=True))
print(json.dumps(dict(model=M,reference=key,rows=out,computed_scope_only=True,full_project_closed=False),sort_keys=True,ensure_ascii=False,indent=2))
