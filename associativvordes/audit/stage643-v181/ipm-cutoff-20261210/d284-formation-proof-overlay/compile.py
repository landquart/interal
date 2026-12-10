"""Rejoin exact documented formation in five German readings, without admission."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]); p=Path(__file__).parent/'evidence'
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
T='stage643_v181_reconciled_census'
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args,h=None):
 sha=get(t,w,args)[1]
 if h is not None:assert h==sha
 return [t,w,list(args),sha]
def base_row(cid,d,sha,j,md,kind,x,locks):
 assert j['status']=='undecided' and not j.get('model') and not j['holds']
 assert d['source_articles']==1 and not d['supplementary_slots'] and d['family'].startswith('et11:family:')
 return dict(census_id=cid,census_sha256=sha,source=j['source'],raw_glosses=j['glosses'],family=d['family'],language='de',reference=d['reference'],
             proposed_model=md,disposition=kind,proof=x,locks=locks,membership_admitted=False,frequency_changed=False,rank_changed=False,
             whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
c=json.loads(subprocess.check_output([sys.executable,str(p/'de'/'replay.py'),str(src)]))
assert c['formation_DB_changes']==c['membership_changes']==c['frequency_changes']==0
out=[]
for k,kind in [('Aktivator','exact_formation_documented_admission_separate'),('Mirakelfrucht','exact_formation_with_gloss_correction_subreading_only')]:
 x=c['cases'][k]; cid=x['census']; d,sha=get(T,'id=?',(cid,));j=d['slots'][x['source_reading'][2]];assert sha==x['census_SHA']
 md=x['scope_routing_proposal'];assert md==x['proven_existing_parent']['model']
 l=[lock(T,'id=?',(cid,),sha),lock('membership','id=?',(x['proven_existing_parent']['scope'],),x['proven_existing_parent']['SHA']),lock('model','id=?',(md,),x['existing_model_SHA'])]
 if k=='Aktivator':
  l.append(lock('stage643_v100_exact_grad_habit_aktiv_manualis','model=? AND reference=? AND reading=?',(md,d['reference'],':'.join(map(str,j['source'][:2]))+':0'),x['protected_generic_zero_slot_SHA']))
  assert x['do_not_touch_other_slots']==[0,1,2] and all(d['slots'][i]['status'] in {'prior_exact_scope_hold','undecided'} for i in [0,1,2])
 else:
  l.append(lock('stage643_v23_shared_exact_morphology_cohorts','model=? AND reference=? AND reading=?',(md,d['reference'],'de-scoped-native:Mirakelfrucht'),x['prior_formation_SHA']))
  x['reviewed_glossa_annotation']='The plant is Synsepalum dulcificum, family Sapotaceae; the archived Ericaceae qualifier is preserved as raw source, not inherited.'
 out.append(base_row(cid,d,sha,j,md,kind,x,l))
# Single existing documentary stem branch for already scoped political-state subreadings.
st='stage643:model:st:de:latin-pivot:status';v='stage643_v111_exact_factor_state_and_national_proofs'
for k,no in [('Industriestaat',407245),('Kleinstaat',895710),('Nachtwächterstaat',441001)]:
 ref=k+'\tnoun'; cid,raw=db.execute(f"SELECT id,payload FROM {T} WHERE json_extract(payload,'$.language')='de' AND json_extract(payload,'$.reference')=?", (ref,)).fetchone()
 d=json.loads(raw);dsh=hashlib.sha256(raw.encode()).hexdigest();j,=d['slots'];b,ln,i,bh,_=j['source'];assert ln==no and i==0
 cond='model=? AND reference=? AND reading=?'; args=(st,ref,f'{b}:{ln}:{i}')
 z,zh=get(v,cond,args)
 role,=[y for y in d['all_prior_source_roles'] if y['model']==st and y['table']==v and y['key']==args[-1]]
 assert role['sha256']==zh and z['classification']=='fresh_bounded_documentary_subreading' and not z['membership_admitted']
 u=z['underlying_source'];w=u['physical_source_reading']; assert (w['source_edition'],w['physical_line'],w['slot']['slot'],w['raw_sha256'],w['slot']['glosses'])==(b,ln,i,bh,j['glosses'])
 assert u['base_scope']=='et11:membership:11155' and u['explicit_frozen_compound_etymology'].endswith('Staat')
 _,parid=db.execute('SELECT m.language,b.model_id FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.id=?',(u['base_scope'],)).fetchone(); assert parid==st
 l=[lock(T,'id=?',(cid,),dsh),lock(v,cond,args,zh),lock('membership','id=?',(u['base_scope'],)),lock('model','id=?',(st,))]
 note='The independent source confirms the bounded political-state subreading only; preserve all raw qualifiers and do not infer whole-entry semantic equivalence, a new membership, or the absence of other branches.'
 x=dict(stored_evidence_SHA=zh,stored_evidence=u,interpretation_boundary=note,locked_admitted_parent_scope=u['base_scope'])
 out.append(base_row(cid,d,dsh,j,st,'prior_evidence_rejoined_bounded_formation_subreading_only',x,l))
assert len({r['census_id'] for r in out})==5
s=dict(scope_overlays=sorted(out,key=lambda r:r['census_id']),not_admission=True,old_version_frozen=True,additional_documentary_holds=dict(Datei=c['cases']['Datei'],PON=c['PON_fallback']))
print(json.dumps(s,sort_keys=True,ensure_ascii=False,indent=2))
