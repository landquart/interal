"""Reconcile previously known exact effectivus scope with owner r138; no model mutation."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
M='stage643:model:fac:en:'
old=M+'prefix:out:ex'
x,xh=p('stage643_v181_reconciled_census','id=?',('dd27b706231354a36a3629dcfd5cce66824c0cc217951294196aa3c3405c8058',))
s=x['slots'][2];ref=x['reference'];assert ref=='effective\tadj' and s['status']=='undecided' and not s['holds']
lr,=x['all_prior_source_roles'];e,eh=p(lr['table'],'model=? AND reference=? AND reading=?',(lr['model'],ref,lr['key']))
assert lr['model']==old and eh==lr['sha256']
u=e['underlying_source']
assert u['source_sense']==s['source'][-1] and u['source_line']==s['source'][1]==44349 and u['source_slot']==s['source'][2]==2 and u['source_row_sha256']==s['source'][3] and u['source_glosses']==s['glosses']
assert 'Latin effectīvus' in u['literal_formation'] and 'from efficiō' in u['literal_formation'] and not u['membership_admitted']
r,rh=p('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(old,138))
assert r['authority']=='user_direct_correction' and not r['legacy_model_survives'] and not r['comparator_arrays_copied_to_children']
keys={i.rsplit(':',1)[-1]:m for i,m in r['exact_scope_routing'].items()}
assert set(keys.values())=={M+'latin-pivot:'+t for t in ('effectus','efficiens','efficax')}
assert not c.execute("SELECT id FROM model WHERE id IN (?,?)",(old,M+'latin-pivot:effectivus')).fetchall()
pinned={k:p('model','id=?',(r,))[1] for k,r in keys.items()}
d=dict(prior_exact_source_key=s['source'],census_sha256=xh,exact_verified_historical_leaf_hash=eh,verified_original_locators=u['independent_base_proof'],
  source_locators=['https://www.cnrtl.fr/etymologie/effectif','https://www.e-rara.ch/download/pdf/25719496.pdf#page=6'],
  proposed_distinct_evidentiary_branch='effectivus_after_efficio',first_postroot_formative_candidate='-ivus',
  older_ex_shared_not_sufficient=True,owner_revision=138,owner_revision_sha256=rh,owner_approved_other_routes=keys,current_model_SHA_by_bounded_scope=pinned,
  distinguish_from_inherited_inflection='efficere, effectum supine can witness stem shape but is not evidence that the lexical effectus noun was a donor',
  avoid='No automatic active registry ID, membership, frequency, candidate or ranking migration. This documents exact slot 2 only; semantic extensions remain distinct.',
  specific_owner_approval_of_this_scope=False,counts_as_resolved=False)
print(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2))
