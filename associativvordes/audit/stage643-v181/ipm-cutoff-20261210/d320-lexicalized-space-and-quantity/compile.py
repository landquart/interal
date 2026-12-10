"""Shared ST/TEND/VEN and German formative branches."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v319_national_formation_scope_overlay'})=='3edf1e446e99439d47e6c14430f5aa4b15eb3cfc604e00dd2ed4fc3a90c01b13'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v319_effective_scope_formation'
out=[]
def base(cid,k,raw,gloss,xh,ref,up=None):
 x,h=p(T,'id=?',(cid,));s=x['slots'][k]
 assert h==xh and x['reference']==ref and s['source']==raw and s['glosses']==gloss
 assert s['status']=='undecided' and not s['holds'] and not s.get('model')
 old,m=c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()
 if up:
  z=json.loads(old)
  assert hashlib.sha256(old.encode()).hexdigest()==up and m is None and z['disposition'] in ('bounded_formation_subreading_only','prior_evidence_rejoined_bounded_formation_subreading_only') and z['source']==raw and z['reference']==ref
 else: assert (old,m)==(None,None)
 return dict(census_id=cid,census_sha256=h,source=raw,view_slot=k,raw_glosses=gloss,
     family=x['family'],language=x['language'],reference=ref,locks=[lock(T,'id=?',(cid,))],
     membership_admitted=False,frequency_changed=False,rank_changed=False,
     whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
def positive(row,j,m,key,msha,asha):
 row['locks'] += [lock('model','id=?',(m,)),lock('membership','id=?',(key,))]
 assert [x[3] for x in row['locks'][-2:]]==[msha,asha]
 assert c.execute('SELECT model_id FROM binding WHERE membership_id=?',(key,)).fetchone()==(m,)
 out.append(dict(row,proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=j))
en=replay('en-new/replay.py')
for k in ('membership_changes','source_interval_changes','rank_changes','global_certified'): assert not en.get(k,False)
for j in en['formation_only_rows']:
 a=j['existing_anchor']; assert not j['membership_admitted'] and not j['freq_changed'] and not j['rank_changed']
 row=base(j['census_id'],j['source_slot'],j['source_tuple'],j['glosses'],j['census_sha256'],j['reference'],j.get('prior_bounded_overlay_SHA'))
 assert row['language']=='en'
 positive(row,j,j['exact_formation_model'],a['scope'],a['model_sha'],a['scope_sha'])
checks=[]
de=replay('de-d334/replay.py',e/'de-d334'/'native.json')
assert not any(de[k] for k in ('admission_changes','frequency_changes','shared_db_writes'))
checks.append(de['comparison_drafts'])
for j in de['cases'].values():
 assert not j['canonically_admitted']
 a=j['existing_model_anchor']
 for k,raw,gloss in zip(j['new_full_formation_slots'],j['source_readings'],j['source_glosses'],strict=True):
  row=base(j['census'],k,raw,gloss,j['census_SHA'],j['reference'],j.get('prior_bounded_overlay_SHA'))
  assert row['language']=='de'
  positive(row,j,j['proposed_model'],a['scope'],j['model_SHA'],a['SHA'])

assert len(out)==len({(r['census_id'],r['view_slot']) for r in out})==2
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':107,'de':39}
print(json.dumps(dict(exact_count=2,scope_overlays=sorted(out,key=lambda r:(r['census_id'],r['view_slot'])),canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':106,'de':38},
 dependencies=replay('dependencies.py',V),en_holds=[],de_holds=checks,archived_roles=replay('archived_role_triage.py',V)),
 ensure_ascii=False,sort_keys=True,indent=2))
