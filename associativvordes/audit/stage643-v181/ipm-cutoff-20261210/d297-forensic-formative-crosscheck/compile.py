"""EN/DE exact rooted paths and conservative recorded candidate crosscheck."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
en=replay('en-jsp/replay.py')
assert not any(en[k] for k in ('membership_changes','source_interval_changes','rank_changes','global_certified'))
assert len(en['formation_only_rows'])==5 and len(en['wrong_model_scope_evidence'])==7
T='stage643_v181_reconciled_census'; V='stage643_v296_effective_scope_formation'
out=[]
for ok,rows in ((True,en['formation_only_rows']),(False,en['wrong_model_scope_evidence'])):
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
de=replay('de/replay.py',e/'de'/'native-slice.json')
assert not any(de[k] for k in ('admission_changes','frequency_changes','shared_db_writes'))
for word,j in sorted(de['cases'].items()):
 if not j['new_full_formation_slots']: continue
 cid=j['census'];ref=j['reference'];m=j['proposed_model'];anchor=j['existing_model_anchor'];T='stage643_v181_reconciled_census'
 x,xh=p(T,'id=?',(cid,))
 assert xh==j['census_SHA'] and not j['canonically_admitted'] and j['reference']==x['reference']
 locks=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(anchor['scope'],))]
 assert locks[1][3]==j['model_SHA'] and locks[2][3]==anchor['SHA']
 for k,raw,gloss in zip(j['new_full_formation_slots'],j['source_readings'],j['source_glosses'],strict=True):
  s=x['slots'][k]
  assert s['source']==raw and s['status']=='undecided' and not s['holds'] and not s.get('model') and s['glosses']==gloss
  out.append(dict(census_id=cid,census_sha256=xh,source=raw,view_slot=k,raw_glosses=s['glosses'],family=x['family'],language='de',reference=ref,proposed_model=m,disposition='exact_formation_documented_admission_separate',
     proof=j,locks=locks,membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
assert len(out)==15
shared=replay('en-shared/replay.py')
assert len(shared['records'])==15
out.extend(shared['records'])
assert len(out)==len({(r['census_id'],r['view_slot']) for r in out})==30
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'de':93,'en':233}
impact=replay('impact.py')
assert len(impact['records'])==64 and impact['proof_is_recorded_pool_only'] and not impact['complete']
print(json.dumps(dict(exact_count=30,scope_overlays=sorted(out,key=lambda r:(r['census_id'],r['view_slot'])),canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'de':90,'en':206},
 recorded_rank_impact=impact,de_competing_proposal_separate=de['comparison_draft'],
 unresolved_or_bounded=en['unresolved_or_bounded'],en_shared_holds=shared['holds']),
 ensure_ascii=False,sort_keys=True,indent=2))
