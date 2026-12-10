"""Reproducible, exact EN/DE family cohorts and a surviving protected-scope guard."""
import collections,hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
en=replay('en/replay.py')
assert en['counts']=={'ag':15,'loc':11}
R=list(en['records'])
de=replay('de/replay.py',e/'de'/'native.json')
assert not any(de[k] for k in ('admission_changes','frequency_changes','shared_db_writes'))
for word,j in sorted(de['cases'].items()):
 if not j['new_full_formation_slots']: continue
 cid=j['census'];ref=j['reference'];m=j['proposed_model'];anchor=j['existing_model_anchor'];T='stage643_v181_reconciled_census'
 x,xh=p(T,'id=?',(cid,))
 assert xh==j['census_SHA'] and not j['canonically_admitted'] and j['reference']==x['reference']
 locks=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(anchor['scope'],))]
 assert locks[1][3]==j['compared_model_SHA'] and locks[2][3]==anchor['SHA']
 for k,raw in zip(j['new_full_formation_slots'],j['source_readings'],strict=True):
  s=x['slots'][k]
  assert s['source']==raw and s['status']=='undecided' and not s['holds'] and not s.get('model') and s['glosses']==j['all_source_glosses'][k]
  R.append(dict(census_id=cid,census_sha256=xh,source=raw,view_slot=k,raw_glosses=s['glosses'],family=x['family'],language='de',reference=ref,proposed_model=m,disposition='exact_formation_documented_admission_separate',
     proof=j,locks=locks,membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
prio=replay('prioritize.py','stage643_v293_effective_scope_formation')
assert prio['exact_unresolved_scope_counts']=={'de':105,'en':293}
keys={(z['census_id'],z['source_slot']) for co in prio['cohorts'] for z in co['rows']}
assert len(keys)==398 and {(r['census_id'],r['view_slot']) for r in R}<=keys
protect=replay('protected_guard.py')
assert not protect['count_as_ordinary_pending_national_binding'] and not protect['eligible_for_working_binding_restoration']
counts=collections.Counter(r['language'] for r in R)
assert dict(counts)=={'en':26,'de':4}
priority_digest=hashlib.sha256(json.dumps(prio,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False,
 exact_count=len(R),source_scope_counts=counts,development_only=True,ordinary_unbound_canonical_national_memberships=0,
 protected_unbound_archive=protect,prior_native_queue_sha256=priority_digest,native_queue_before=prio['exact_unresolved_scope_counts'],
 native_queue_after={k:n-counts[k] for k,n in prio['exact_unresolved_scope_counts'].items()},
 english_other_documentary_cases_not_applied=en['held'],german_other_documentary_holds={x:j for x,j in de['cases'].items() if not j['new_full_formation_slots']}),
 ensure_ascii=False,sort_keys=True,indent=2))
