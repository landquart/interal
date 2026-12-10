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
def row(cid,x,xh,h,m,kind,proof,l,view_slot):
 need(not h['holds'] and h['status']=='undecided' and not h.get('model'))
 return dict(census_id=cid,census_sha256=xh,source=h['source'],view_slot=view_slot,raw_glosses=h['glosses'],family=x['family'],language=x['language'],reference=x['reference'],
             proposed_model=m,disposition=kind,proof=proof,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
for w,j in sorted(a['cases'].items()):
 if not j['new_full_formation_slots']:continue
 cid=j['census'];ref=j['reference'];m=j['model']; x,xh=get(T,'id=?',(cid,))
 need(xh==j['census_SHA'] and not j['canonically_admitted'])
 l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(j['anchor']['scope'],))]
 need(l[1][3]==j['model_SHA'] and l[2][3]==j['anchor']['SHA'])
 for z in j['prior_roles']:
  l.append(lock(z['table'],'model=? AND reference=? AND reading=?',(z['model'],ref,z['key'])))
  need(l[-1][3]==z['sha256'])
 for k,s in zip(j['new_full_formation_slots'],j['source_readings'],strict=True):
  h=x['slots'][k];need(h['source']==s)
  R.append(row(cid,x,xh,h,m,'exact_formation_documented_admission_separate',j,l,k))
need(len(R)==4)
dv=e/'de-vokal'
vo=json.loads(subprocess.check_output([sys.executable,str(dv/'replay.py'),str(base),str(dv/'native.json')]))
for w,j in sorted(vo['cases'].items()):
 cid=j['census'];ref=j['reference'];m=j['target_model']; x,xh=get(T,'id=?',(cid,));h,=x['slots']
 need(xh==j['census_SHA'] and x['reference']==ref and h['source']==j['source_reading'] and h['glosses']==j['source_gloss'] and not j['canonically_admitted'])
 z=j['prior_role']; l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 l.append(lock(z['table'],'model=? AND reference=? AND reading=?',(m,ref,z['key'])))
 need(l[-1][3]==z['sha256'])
 p=j['active_anchor'];l.append(lock('membership','id=?',(p['scope'],)));need(l[-1][3]==p['SHA'])
 R.append(row(cid,x,xh,h,m,'exact_formation_documented_admission_separate',j,l,0))
need(len(R)==10)
hist=json.loads((e/'history'/'valuation-refine.json').read_bytes())
need(not hist['protected_decisions_released'] and not hist['formation_promotions'])
orig={
 'et11:membership:12356':'stage643_v37_protected_directed_historical_evidence',
 'et11:membership:4210':'stage643_v38_protected_original_historical_study',
 'et11:membership:4217':'stage643_v38_protected_original_historical_study'}
need({j['scope'] for j in hist['records']}==set(orig))
history=[]
for j in hist['records']:
 k=j['scope']
 L=[lock('stage643_national_history_evidence','id=?',(k,)),lock('direct_model_review','scope=?',(k,)),
    lock('residual','id=?',(k,)),lock(orig[k],'scope=?',(k,)),lock('stage643_national_residual_reconciliation','id=?',(k,))]
 need([z[3] for z in L[:4]]==[j[x] for x in ('national_history_before_SHA','direct_review_before_SHA','residual_before_SHA','historic_proof_before_SHA')])
 need(not any(j[x] for x in ('admission_or_binding_change','rank_changed','frequency_changed','decisive_for_all_alternatives')))
 status,_=get('stage643_national_residual_reconciliation','id=?',(k,))
 need(status['locked'] and status['status']=='historical_alternatives_not_resolved' and status['models']==j['alternative_models'])
 history.append(dict(j,locks=L))
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False,
 additional_documentary_holds={'Druckschrift':a['cases']['Druckschrift']},protected_history_supplement=history,archived_Newton_source_SHA=hist['archived_Newton_source_SHA']),sort_keys=True,ensure_ascii=False,indent=2))
