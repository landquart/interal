"""EN/DE domain-aware native formation plus exact old recorded stability bounds."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src,approved_bnc=map(Path,sys.argv[1:]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
en=replay('en-ced/replay.py')
assert not any(en[k] for k in ('membership_changes','source_interval_changes','rank_changes','global_certified'))
assert len(en['formation_only_rows'])==5 
T='stage643_v181_reconciled_census'; V='stage643_v297_effective_scope_formation'
out=[]
for ok,rows in ((True,en['formation_only_rows']),):
 for j in rows:
  cid=j['census_id'];k=j['source_slot'];x,xh=p(T,'id=?',(cid,));s=x['slots'][k]
  assert xh==j['census_sha256'] and x['reference']==j['reference'] and x['language']=='en'
  assert j['not_membership_admission'] and j['old_comparators_untouched'] and j['provenance_exact_scope_only']
  assert j['source_tuple']==s['source'] and j['glosses']==s['glosses'] and s['status']=='undecided' and not s['holds'] and not s.get('model')
  assert c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
  locks=[lock(T,'id=?',(cid,))]
  if ok:
   m=j['exact_formation_model']; anchor=j['active_model_anchor']
   locks+=[lock('model','id=?',(m,)),lock('membership','id=?',(anchor['scope'],))]
   assert locks[1][3]==anchor['model_SHA'] and locks[2][3]==anchor['membership_SHA']
   status='exact_formation_documented_admission_separate'
  else:
   m=None
   wrong,_=p('model','id=?',(j['documented_not_target_model'],))
   assert wrong['family']==x['family']=='et11:family:salv' and j['no_bare_ref_pruning'] and bool(j['analysis'])
   locks.append(lock('model','id=?',(j['documented_not_target_model'],)))
   status='documented_different_branch_from_target_family'
  out.append(dict(census_id=cid,census_sha256=xh,source=s['source'],view_slot=k,raw_glosses=s['glosses'],family=x['family'],language='en',reference=x['reference'],
   proposed_model=m,disposition=status,proof=j,locks=locks,membership_admitted=False,frequency_changed=False,rank_changed=False,
   whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
de=replay('de/replay.py')
assert len(de['formation_only_rows'])==6 and not any(de[k] for k in ('membership_changes','source_interval_changes','rank_changes','global_certified'))
for j in de['formation_only_rows']:
 cid=j['census_id'];k=j['source_slot'];x,xh=p(T,'id=?',(cid,));slot=x['slots'][k]
 assert xh==j['census_sha256'] and x['reference']==j['reference'] and x['language']=='de'
 assert j['not_membership_admission'] and j['old_comparators_untouched'] and j['provenance_exact_scope_only']
 assert j['source_tuple']==slot['source'] and j['glosses']==slot['glosses'] and slot['status']=='undecided' and not slot['holds'] and not slot.get('model')
 assert c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
 m=j['exact_formation_model']; anchor=j['active_model_anchor']
 locks=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(anchor['scope'],))]
 assert locks[1][3]==anchor['model_SHA'] and locks[2][3]==anchor['membership_SHA']
 out.append(dict(census_id=cid,census_sha256=xh,source=slot['source'],view_slot=k,raw_glosses=slot['glosses'],family=x['family'],language='de',reference=x['reference'],
  proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=j,locks=locks,membership_admitted=False,frequency_changed=False,rank_changed=False,
  whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
domain=replay('en-domain/replay.py')
assert len(domain['records'])==11
out.extend(domain['records'])
assert len(out)==len({(r['census_id'],r['view_slot']) for r in out})
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'de':90,'en':206}
counts={l:sum(r['language']==l for r in out) for l in ('en','de')}
assert counts=={'en':16,'de':6}
src_proof=replay('frequency/replay.py',approved_bnc)
assert src_proof['no_lexeme_frequency_writes'] and set(src_proof['cases'])=={'bistability','metastability','photostabilize'}
impact=[]
for w,j in sorted(src_proof['cases'].items()):
 for t,tj in sorted(j['typed_rank_historical_scopes'].items()):
  cid=j['census']; old,oh=p('stage643_v297_prior_recorded_rank_impact','census_id=? AND source_slot=0 AND rank_table=?',(cid,t))
  assert old['reference'].split(chr(9),1)[0]==w and old['disposition']=='tighter_documentary_cap_needed' and j['recorded_F_upper']<old['incumbent_floor']==j['representative_F_lower']
  assert old['recorded_pool_sha256']==tj['pool_SHA'] and tj['raw_typed_edge'] in old['exact_typed_edges']
  impact.append(dict(census_id=cid,source_slot=0,rank_table=t,model=old['model'],reference=old['reference'],source_reading=j['source_reading'],
   previous_impact_sha256=oh,recorded_pool_sha256=tj['pool_SHA'],rank_sha256=old['rank_sha256'],verified_F_upper=j['recorded_F_upper'],
   category_scope_new_proof=j,global_certified=False,top_five_certified=False,source_interval_writes=False))
assert len(impact)==6
branch=replay('effectivus_gate.py')
assert not branch['counts_as_resolved'] and not branch['specific_owner_approval_of_this_scope']
print(json.dumps(dict(exact_count=len(out),scope_overlays=sorted(out,key=lambda r:(r['census_id'],r['view_slot'])),canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={l:q['exact_unresolved_scope_counts'][l]-n for l,n in counts.items()},
 recorded_rank_impact=dict(records=impact,proof_is_recorded_pool_only=True,complete=False,scope_counts={'independent_strict_typed_head_bounds':3},source_receipt=src_proof),
 effectivus_evidentiary_branch_no_admission=branch,en_other_scope_holds=domain['holds'],de_protected_gates=de['untouched_prior_or_bounded']),
 ensure_ascii=False,sort_keys=True,indent=2))
