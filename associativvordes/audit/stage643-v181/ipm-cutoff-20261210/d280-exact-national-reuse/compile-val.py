"""Re-use previously proved prevalence candidate envelopes for the legacy prevail row."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool'; O='stage643_owner_postroot_batch_model_split_history'
m='stage643:model:val:en:prefix:before:prae';s='stage643:model:val:en:french-pivot:prevalence';qs='rank_table=? AND model=?'
def get(t,w,ks):
 s,=db.execute('select payload from '+t+' where '+w,ks).fetchone()
 return json.loads(s),hashlib.sha256(s.encode()).hexdigest()
locks=[]
def save(t,w,ks,h=None):
 q,x=get(t,w,ks);assert h is None or h==x
 locks.append([t,w,list(ks),x]);return q
arch=save(O,'legacy_model=? AND revision=?',(m,130))
assert arch['authority']=='user_direct_correction' and arch['exact_scope_routing']=={'et11:membership:12351':m,'et11:membership:12352':s}
w='et11:lexeme:12351';p0=locks[:];rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 locks=p0[:]
 r,rh=get(t,'model=?',(m,));p,ph=get(Q,qs,(t,m));d=save('stage643_exact_national_recorded_rosters_d269',qs,(t,s));a=d['proof']
 assert a['predecessor_q_sha256']==ph and a['predecessor_rank_sha256']==rh
 eps=a['archived_full_comparator_roster']
 for tb,sha in a['archived'].items():assert save(tb,qs,(t,m),sha)['recorded_competitors']==eps
 v24=a['valuation_already_documented_wrong_route'];old=save('stage643_v24_explicit_historical_wrong_model_guards',qs,(t,m),v24['V24_existing_exact_authority_sha'])
 assert old['exact_removed_edges']==eps[-1:]
 rr,=r['documented_candidates'];f=rr['F'];assert rr['lexeme']==w and rr['typed_frequency'] and p['status']=='coverage_recheck_required' and f[0]==43.15948554541688
 live=p['recorded_competitors']; held=p['unbounded_or_overlapping_recorded_competitors'];z,=live
 assert live==held==eps[:1] and z[1]=='prevalency'
 cap=a['source_proofs']['prevalency']['F_max'];assert cap<13.331<f[0] and cap>0 and eps[-1][-1]<f[0]
 assert a['source_proofs']['prevalency']['bare_optional_only'] and a['source_proofs']['prevalency']['historical_subtitle_point_not_claimed']
 new=[z[:3]+[cap]]
 rows.append(dict(rank_table=t,model=m,winner=w,F=f,live_rank_sha256=rh,live_q_sha256=ph,
     maximum_possible_F=max(cap,eps[-1][-1]),live_edges=live,held_edges=held,new_edges=new,archive_locks=locks,
     recorded_only=True,coverage_complete=False,global_certified=False,
     proof=dict(verified_prior_sibling_row_reused=d,valuation_other_routes_and_numeric_preserved=True)))
print(json.dumps(dict(records=rows,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
