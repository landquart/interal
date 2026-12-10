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
need(len(R)==6)
# Carry forward exact source-local positives across owner-prescribed historical noun
# and participle splits. Each intentionally excludes other slots or word classes.
M='stage643:model:'
OO='stage643_owner_postroot_batch_model_split_history'
sch=[
('f9006f71fe38f87a7dc673194a7e705c7350af71bd740fb4bfa969ede3c25aa4',(1,2,5,6),'solu:en:prefix:separation:ab','solu:en:latin-pivot:absolutus',10826,128,'stage643_v83_exact_remaining_english_typed_roles','documented_exact_rejoined_source_reading'),
('4d947d71418fd71ca8ba0f523fec344de42d71b850d366170d9ec2758493c599',(0,),'solu:en:prefix:separation:ab','solu:en:latin-pivot:absolutus',10826,128,'stage643_v61_exact_written_mark_and_sol_voc_cohorts','documented_exact_sol_voc_national_scope'),
('7f99e059834e18cd038341bb2793b89e692b7630b9d0d9069541f5b911d6d1d8',(0,),'dic:en:prefix:against:contra','dic:en:latin-pivot:contradictio',3662,126,'stage643_v73_exact_final_small_typed_cohorts','documented_exact_short_national_exact_national_scope'),
('eb4bb422077d1076ce7481466d841c62c32135a2dd0ccb4b22a994669c8363ac',(0,),'cogn:en:prefix:back:re','cogn:en:latin-pivot:recognitio',2859,126,'stage643_v49_exact_concept_model_and_specialized_cohorts','documented_exact_conceptual_or_action_scope')]
for cid,keys,legacy,model,no,rv,table,role in sch:
 old=M+legacy; m=M+model; iid=f'et11:membership:{no}'
 x,xh=get(T,'id=?',(cid,));ref=x['reference'];need(x['language']=='en')
 ev,eh=get(OO,'legacy_model=? AND revision=?',(old,rv));need(ev['authority']=='user_direct_correction' and ev['exact_scope_routing'][iid]==m)
 b,bh=get('membership','id=?',(iid,));need(c.execute('SELECT model_id FROM binding WHERE membership_id=?',(iid,)).fetchone()==(m,))
 b0=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(iid,)),lock(OO,'legacy_model=? AND revision=?',(old,rv))]
 for i in keys:
  h=x['slots'][i]; src,line,slot,bsha,sense=h['source']
  rr,=[z for z in x['all_prior_source_roles'] if z['table']==table and z['key']==sense and z['classification']==role and z['scope_only']]
  q='model=? AND reference=? AND reading=?';args=(old,ref,sense);v,vh=get(table,q,args)
  need(vh==rr['sha256'] and v['classification']==role and not v['membership_admitted'])
  u=v['underlying_source']
  need((u['source_edition'],u['source_line'],u['source_slot'],u['source_sense'],u['source_glosses'])==(src,line,slot,sense,h['glosses']))
  need(u.get('source_hash',u.get('source_row_sha256',u.get('physical_hash')))==bsha)
  why=u.get('reason') or u.get('review_reason')
  kind='exact_formation_documented_admission_separate'
  if ref=='absolute state\tnoun':
   need(u['source_specific_publisher_witnesses'] and u['independent_active_anchor']['scope']==iid)
   need(u['literal_formation'] in ('Calque of Latin status absolūtus.','Compound of absolute + state.'))
   if i==5:kind='bounded_formation_subreading_only'
  if ref=='interrecognition\tnoun':
   need(u['literal_formation']=='From inter- + recognition.' and u['independent_base_proof'])
   kind='bounded_formation_subreading_only'
   why+=' Documentary route only; do not identify the active perceptual meaning with the formal recognition meaning.'
  if ref=='self-contradiction\tnoun':
   need(u['independent_base_proof'] and 'From self- + contradiction.' in u['literal_formation'])
   for rt in ('stage643_model_rank','stage643_working_rank'):
    z,zh=get('stage643_exact_national_recorded_rosters_d281','rank_table=? AND model=?',(rt,old))
    need(z['structural_rank_only_guards'] and any(t[1]==ref for t in z['proof']['archived_roster']))
  j=dict(source_kind=role,older_donor_context=u,exact_owner_scope=iid,exact_owner_revision=rv,exact_analysis=why,
     parent_role_match=b.get('word'),prior_rank_unchanged=True,whole_head_not_inferred=True)
  R.append(row(cid,x,xh,h,m,kind,j,b0+[lock(table,q,args)],i))
need(len(R)==13)
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False),sort_keys=True,ensure_ascii=False,indent=2))
