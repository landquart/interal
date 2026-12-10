"""Rejoin exact German native formation routes without changing alternate editions."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
base=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'; d=e/'de'
c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,selector,args):
 a,=c.execute('select payload from '+t+' where '+selector,args).fetchone()
 return json.loads(a),hashlib.sha256(a.encode()).hexdigest()
def lock(t,q,args):
 obj,hs=get(t,q,args);return [t,q,list(args),hs]
def need(v):
 if not v:raise ValueError('exact documentary receipt or stable owner/model evidence missing')
T='stage643_v181_reconciled_census'
a=json.loads(subprocess.check_output([sys.executable,str(d/'replay.py'),str(base),str(d/'native.json')]))
need(not any(a[k] for k in ('admission_changes','frequency_changes','shared_db_writes')))
R=[]
def row(cid,x,xh,h,m,kind,proof,l):
 need(not h['holds'] and h['status']=='undecided' and not h.get('model'))
 return dict(census_id=cid,census_sha256=xh,source=h['source'],raw_glosses=h['glosses'],family=x['family'],language=x['language'],reference=x['reference'],
             proposed_model=m,disposition=kind,proof=proof,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
for w,j in sorted(a['cases'].items()):
 cid=j['census'];ref=j['reference'];m=j['target_model']; x,xh=get(T,'id=?',(cid,));h,=x['slots']
 need(xh==j['census_SHA'] and x['reference']==ref and h['source']==j['source_reading'] and h['glosses']==j['source_gloss'] and not j['canonically_admitted'])
 z=j['prior_role']; l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 l.append(lock(z['table'],'model=? AND reference=? AND reading=?',(m,ref,z['key'])))
 need(l[-1][3]==z['sha256'])
 p=j['active_anchor'];l.append(lock('membership','id=?',(p['scope'],)));need(l[-1][3]==p['SHA'])
 kind='bounded_formation_subreading_only' if w in ('Themavokal','importorientiert') else 'exact_formation_documented_admission_separate'
 R.append(row(cid,x,xh,h,m,kind,j,l))
need(len(R)==5)
d=e/'en'
eng=json.loads(subprocess.check_output([sys.executable,str(d/'replay.py'),str(base)]))
need(not any(eng[k] for k in ('membership_changes','rank_changes','source_interval_changes','global_certified')))
table_by_ref={'indeficient\tadj':'stage643_v44_exact_disambiguated_historical_parent_scopes',
 'hydrosecurity\tnoun':'stage643_v52_exact_reused_physical_national_cohorts',
 'preremote\tadj':'stage643_v59_exact_moderation_and_model_cohorts'}
for j in eng['formation_only_rows']:
 cid=j['census_id']; ref=j['reference'];m=j['exact_formation_model']; x,xh=get(T,'id=?',(cid,)); k=j['source_slot'];h=x['slots'][k]
 need(xh==j['census_sha256'] and x['reference']==ref and x['language']=='en' and j['not_membership_admission'] and j['old_comparators_untouched'])
 need(j['source_tuple']==h['source'] and j['glosses']==h['glosses'])
 l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 old=j['retired_or_pre_split_archive_model']
 l.append(lock(table_by_ref[ref],'model=? AND reference=? AND reading=?',(old,ref,h['source'][-1])))
 need(l[-1][3]==j['prior_V_proof_SHA'])
 an=j['active_model_anchor']
 l.append(lock('membership','id=?',(an['scope'],)));need(l[-1][3]==an['membership_SHA'] and l[1][3]==an['model_SHA'])
 for rev,z in j['owner_events'].items():
  l.append(lock('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(old,int(rev))))
  need(l[-1][3]==z['owner_SHA'])
 R.append(row(cid,x,xh,h,m,'exact_formation_documented_admission_separate',j,l))
need(len(R)==8)
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['source'][2])),canonical_changes=False,additional_holds=eng['bounded']+eng['held']),sort_keys=True,ensure_ascii=False,indent=2))
