"""Rejoin new exact EN/DE donor scopes and the narrowly bounded recorded-ranking audit."""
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
def row(cid,x,xh,h,m,proof,l,view_slot):
 need(not h['holds'] and h['status']=='undecided' and not h.get('model'))
 return dict(census_id=cid,census_sha256=xh,source=h['source'],view_slot=view_slot,raw_glosses=h['glosses'],family=x['family'],language=x['language'],reference=x['reference'],
             proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=proof,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
R=[]
p0=e/'en'; en=json.loads(subprocess.check_output([sys.executable,str(p0/'replay.py'),str(base)]))
need(not any(en[k] for k in ('membership_changes','rank_changes','source_interval_changes','global_certified')))
for j in en['formation_only_rows']:
 cid=j['census_id']; ref=j['reference'];m=j['exact_formation_model']; x,xh=get(T,'id=?',(cid,)); k=j['source_slot'];h=x['slots'][k]
 need(xh==j['census_sha256'] and x['reference']==ref and x['language']=='en' and j['not_membership_admission'] and j['old_comparators_untouched'])
 need(j['source_tuple']==h['source'] and j['glosses']==h['glosses'])
 l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 an=j['active_model_anchor']
 l.append(lock('membership','id=?',(an['scope'],)));need(l[-1][3]==an['membership_SHA'] and l[1][3]==an['model_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,k))
need(len(R)==6)
dd=e/'de';de=json.loads(subprocess.check_output([sys.executable,str(dd/'replay.py'),str(base),str(dd/'native-slice.json')]))
need(not any(de[k] for k in ('admission_changes','frequency_changes','shared_db_writes')))
for w,j in sorted(de['cases'].items()):
 if not j['new_full_formation_slots']:continue
 cid=j['census'];ref=j['reference'];m=j['proposed_model'];x,xh=get(T,'id=?',(cid,));h,=x['slots']
 need(xh==j['census_SHA'] and h['source']==j['source_reading'] and h['glosses']==j['source_gloss'] and not j['canonically_admitted'])
 z=j['existing_model_anchor'];l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(z['scope'],))]
 need(l[-1][3]==z['SHA'] and l[1][3]==j['model_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,0))
need(len(R)==11)
impact=json.loads(subprocess.check_output([sys.executable,str(e/'impact.py'),str(base)]))
need(impact['proof_is_recorded_pool_only'] and not impact['complete'] and len(impact['records'])==46)
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False,
 recorded_rank_impact=impact),sort_keys=True,ensure_ascii=False,indent=2))
