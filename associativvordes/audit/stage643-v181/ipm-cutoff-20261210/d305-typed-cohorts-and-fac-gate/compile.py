"""Shared ST/TEND/VEN and German formative branches."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v304_national_formation_scope_overlay'})=='d61610e956c89efe993baeba0808f835526aded014e2c55ce60634782d4213f4'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v304_effective_scope_formation'
out=[]
e1=replay('en-d308/replay.py'); e2={'formation_only_rows':[],'untouched_prior_or_bounded':[],'membership_changes':0,'source_interval_changes':0,'rank_changes':0,'global_certified':False}
for s in (e1,e2):
 assert not any(s[k] for k in ('membership_changes','source_interval_changes','rank_changes','global_certified'))
def base(cid,k,raw,gloss,xh,ref):
 x,h=p(T,'id=?',(cid,));s=x['slots'][k]
 assert h==xh and x['reference']==ref and s['source']==raw and s['glosses']==gloss
 assert s['status']=='undecided' and not s['holds'] and not s.get('model')
 assert c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
 return dict(census_id=cid,census_sha256=h,source=raw,view_slot=k,raw_glosses=gloss,
     family=x['family'],language=x['language'],reference=ref,locks=[lock(T,'id=?',(cid,))],
     membership_admitted=False,frequency_changed=False,rank_changed=False,
     whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
def positive(row,j,m,key,msha,asha):
 row['locks'] += [lock('model','id=?',(m,)),lock('membership','id=?',(key,))]
 assert [x[3] for x in row['locks'][-2:]]==[msha,asha]
 assert c.execute('SELECT model_id FROM binding WHERE membership_id=?',(key,)).fetchone()==(m,)
 out.append(dict(row,proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=j))
for j in e1['formation_only_rows']+e2['formation_only_rows']:
 a=j['active_model_anchor']
 row=base(j['census_id'],j['source_slot'],j['source_tuple'],j['glosses'],j['census_sha256'],j['reference'])
 assert row['language']=='en'
 positive(row,j,j['exact_formation_model'],a['scope'],a['model_SHA'],a['membership_SHA'])
aux=replay('en-alias/replay.py')['orthographic_alias_evidence']; assert len(aux)==1
for j in aux:
 a=j['active_model_anchor']; m=j['exact_formation_model']
 row=base(j['census_id'],j['source_slot'],j['source_tuple'],j['glosses'],j['census_sha256'],j['reference'])
 assert row['reference']=='localise\tverb' and j['formation_route_status']=='orthographic_variant_of_existing_lexeme_no_new_derivative'
 row['locks'] += [lock('model','id=?',(m,)),lock('membership','id=?',(a['scope'],))]
 assert [x[3] for x in row['locks'][-2:]]==[a['model_SHA'],a['membership_SHA']]
 assert c.execute('SELECT model_id FROM binding WHERE membership_id=?',(a['scope'],)).fetchone()==(m,)
 out.append(dict(row,proposed_model=None,disposition='documented_orthographic_alias_of_existing_lexeme',proof=j))
checks=[]
for sub in ('de-d318',):
 de=replay(sub+'/replay.py',e/sub/'native.json')
 assert not any(de[k] for k in ('admission_changes','frequency_changes','shared_db_writes'))
 checks.append(de['comparison_drafts'])
 for j in de['cases'].values():
  assert not j['canonically_admitted']
  a=j['existing_model_anchor']
  for k,raw,gloss in zip(j['new_full_formation_slots'],j['source_readings'],j['source_glosses'],strict=True):
   row=base(j['census'],k,raw,gloss,j['census_SHA'],j['reference'])
   assert row['language']=='de'
   positive(row,j,j['proposed_model'],a['scope'],j['model_SHA'],a['SHA'])
assert len(out)==len({(r['census_id'],r['view_slot']) for r in out})==6
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':127,'de':63}
print(json.dumps(dict(exact_count=6,scope_overlays=sorted(out,key=lambda r:(r['census_id'],r['view_slot'])),canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':123,'de':61},
 dependencies=replay('dependencies.py',V),en_holds=e1['untouched_prior_or_bounded']+e2['untouched_prior_or_bounded'],de_holds=checks,fac_noncanonical_proposal=replay('effectivus_exact_proposal.py')),
 ensure_ascii=False,sort_keys=True,indent=2))
