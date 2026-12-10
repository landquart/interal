"""Rejoin two studied protected history records, with live sensitivity gates, not decisions."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
base=Path(sys.argv[1]); f=Path(__file__).parent/'evidence'/'source-receipt.json'
x=json.loads(f.read_bytes()); c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True); c.execute('pragma query_only=ON')
def get(t,selector,args):
 a,=c.execute('select payload from '+t+' where '+selector,args).fetchone()
 return json.loads(a),hashlib.sha256(a.encode()).hexdigest()
def need(v):
 if not v:raise ValueError('protected history or exact sensitivity proof does not match')
H='stage643_national_history_evidence';N='stage643_national_residual_reconciliation'
pattern={'indict':('et11:membership:3655',['dic:en:latin-pivot:dicto','dic:en:latin-pivot:indico']),
'cedural':('s642:membership:ce359a15cad3dbaa7f26d9c4a5be9333842f3d804f302863be69f7c6c87d2935',['ced:en:prefix:intensive:con','ced:en:prefix:back:re'])}
out=[]
for w,(uid,models) in pattern.items():
 h=x['protected'][w]; n,nh=get(N,'id=?',(uid,)); d,dh=get('direct_model_review','scope=?',(uid,));r,rh=get('residual','id=?',(uid,))
 need(h['scope']==n['scope']==d['scope']==uid and (nh,dh,rh)==(h['reconciliation_SHA'],h['direct_review_SHA'],h['residual_SHA']))
 need(n['locked'] and d['protected'] and n['status']=='historical_alternatives_not_resolved' and d['retained_model_choices']==h['retained_prior_hypotheses'])
 need(not c.execute('SELECT 1 FROM binding WHERE membership_id=?',(uid,)).fetchone() and not c.execute(f'SELECT 1 FROM {H} WHERE id=?',(uid,)).fetchone())
 v={}
 for t in ('stage643_model_rank','stage643_working_rank'):
  v[t]={}
  for mk in models:
   m='stage643:model:'+mk
   if not c.execute(f'SELECT 1 FROM {t} WHERE model=?',(m,)).fetchone():
    need(m.endswith(':indico'));v[t][m]={'registered':False};continue
   p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));rr,rrh=get(t,'model=?',(m,))
   edge=[z for z in p['recorded_competitors'] if z[1]==uid]
   need((len(edge)==1 and edge[0][0]=='internal') or (w=='cedural' and t=='stage643_working_rank' and not edge))
   floor=p['representative_F_lower']
   doc=max((z['F'][0] for z in rr['documented_candidates']),default=0)
   v[t][m]=dict(rank_SHA=rrh,recorded_pool_SHA=ph,registered=True,comparison=edge,public_state=p['status'],
    unique_current_floor=floor,strongest_documented_lower=doc,competitor_upper_exceeds_guaranteed_doc_floor=edge[0][-1]>=doc if edge else None)
 if w=='indict':
  old,oh=get('stage643_v38_protected_original_historical_study','scope=?',(uid,))
  need(old['classification']=='protected_directional_conflict_remains' and oh==h['V38_proof_SHA'])
  finding=x['historical']
 else:
  finding={'scope_attestation_search':x['cedural_false_positives'],
   'remaining_gate':'Independent exact cedural in the stated meaning with a source that accounts for the -ur- segment. A page split in procedural is not a word attestation.'}
 hs=hashlib.sha256(f.read_bytes()).hexdigest()
 out.append(dict(id=uid,word=w,language='en',protected_unchanged=True,admission_or_binding_change=False,decisive_for_all_alternatives=False,
  historical_models_preserved=h['retained_prior_hypotheses'],previous_preference=h['preferred_model_unchanged'],dictionary_receipt_sha256=hs,
  parent_reconciliation_SHA=nh,direct_review_SHA=dh,residual_SHA=rh,source_files_SHA=x['source_files_SHA'],
  verified_audit_sha256=x['verified_audit_sha256'],finding=finding,interpretation=x['interpretations'][w],exact_sensitivity=v))
need(len(out)==2)
T='stage643_v181_reconciled_census'
dir0=Path(__file__).parent/'evidence'/'de'
replayed=json.loads(subprocess.check_output([sys.executable,str(dir0/'replay.py'),str(base),str(dir0/'native.json')]))
need(not any(replayed[k] for k in ('admission_changes','frequency_changes','shared_db_writes')))
def lock(t,q,args):
 obj,hs=get(t,q,args);return [t,q,list(args),hs]
R=[]
for w,j in sorted(replayed['cases'].items()):
 if not j['formed_slots']:continue
 cid=j['census']; ref=j['reference'];m=j['target_model']; x,xh=get(T,'id=?',(cid,))
 need(xh==j['census_SHA'] and x['reference']==ref and not j['canonically_admitted'])
 z=j['prior_accepted_source_role']; l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 l.append(lock(z['table'],'model=? AND reference=? AND reading=?',(m,ref,z['key'])))
 need(l[-1][3]==z['sha256'])
 a=j['model_anchor_not_semantic_parent']; l.append(lock('membership','id=?',(a['scope'],)));need(l[-1][3]==a['SHA'])
 for si,sk in zip(j['formed_slots'],j['source_readings'],strict=True):
  y=x['slots'][si]
  need(y['status']=='undecided' and not y.get('model') and not y['holds'] and sk==y['source'])
  R.append(dict(census_id=cid,census_sha256=xh,source=sk,raw_glosses=y['glosses'],family=x['family'],language='de',reference=ref,
             proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=j,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
need(len(R)==4)
dir1=Path(__file__).parent/'evidence'/'en'
eng=json.loads(subprocess.check_output([sys.executable,str(dir1/'replay.py'),str(base)]))
need(not any(eng[k] for k in ('old_edge_retarget_or_deletion_applied','membership_changes','rank_changes','source_interval_changes','global_certified')))
for j in eng['formation_only_rows']:
 cid=j['census_id']; ref=j['reference'];m=j['exact_formation_model']; x,xh=get(T,'id=?',(cid,)); k=j['source_slot'];y=x['slots'][k]
 need(xh==j['census_sha256'] and x['reference']==ref and x['language']=='en' and j['not_membership_admission'] and j['old_comparators_untouched'])
 need(y['status']=='undecided' and not y.get('model') and not y['holds'] and j['source_tuple']==y['source'] and j['glosses']==y['glosses'])
 l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 l.append(lock('stage643_v53_exact_grammar_and_technical_national_cohorts','model=? AND reference=? AND reading=?',(j['retired_archival_model'],ref,j['source_sense'])))
 need(l[-1][3]==j['reuses_V53_exact_proof_SHA'])
 for z in j['new_source_only_operational_anchor']:
  l.append(lock('membership','id=?',(z['scope'],)));need(l[-1][3]==z['membership_SHA'])
  need(l[1][3]==z['national_model_SHA'])
 R.append(dict(census_id=cid,census_sha256=xh,source=y['source'],raw_glosses=y['glosses'],family=x['family'],language='en',reference=ref,
             proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=j,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
need(len(R)==6)
print(json.dumps(dict(historical_evidence=out,scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['source'][2])),canonical_changes=False,
 additional_documentary_holds={'Abschrift':replayed['cases']['Abschrift'],'TRIBU_English':eng['blocked']}),sort_keys=True,ensure_ascii=False,indent=2))
