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
def row(cid,x,xh,h,m,proof,l,view_slot):
 need(not h['holds'] and h['status']=='undecided' and not h.get('model'))
 return dict(census_id=cid,census_sha256=xh,source=h['source'],view_slot=view_slot,raw_glosses=h['glosses'],family=x['family'],language=x['language'],reference=x['reference'],
             proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=proof,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
R=[];d=e/'en'
eng=json.loads(subprocess.check_output([sys.executable,str(d/'replay.py'),str(base)]))
need(not any(eng[k] for k in ('membership_changes','rank_changes','source_interval_changes','global_certified')))
table_by_ref={'aberrational\tadj':'stage643_v69_exact_documented_family_cohorts',
 'distribution-free\tadj':'stage643_v72_exact_literary_and_physical_cohorts',
 'manumissive\tadj':'stage643_v35_exact_donor_and_technical_native_readings'}
O='stage643_owner_postroot_batch_model_split_history'
M='stage643:model:'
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
  l.append(lock(O,'legacy_model=? AND revision=?',(old,int(rev))))
  need(l[-1][3]==z['owner_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,k))
need(len(R)==3)
specs=[
 ('d9bf236baa21641873298b8c85a268736158775c548253204f41dbf40740ac09',0,'fac:en:prefix:under:sub','fac:en:latin-pivot:sufficiens',1160,127,'stage643_v37_exact_primary_and_relational_national_readings','sufficient + -ly'),
 ('e2cdc7841380c88bef628c7d3b7743d72fd2bd9f015972cdb768b1fcdc8cd463',0,'reg:en:prefix:negative:in','reg:en:latin-pivot:correctus',9954,158,'stage643_v42_exact_native_first_event_roles','incorrect + -ly'),
 ('fdb5d865fc0f69842329f58839ce8bf0c5427dbcb7f0c822640f7510ca6d00b8',0,'cred:en:prefix:negative:in','cred:en:latin-pivot:credibilis',3143,150,'stage643_v30_english_primary_exact_historical_word_roles','Latin incredibilitas'),
 ('fdb5d865fc0f69842329f58839ce8bf0c5427dbcb7f0c822640f7510ca6d00b8',1,'cred:en:prefix:negative:in','cred:en:latin-pivot:credibilis',3143,150,'stage643_v113_exact_cred_voc_form_sal','Latin incredibilitas'),
 ('d59009d3fd624d6544fabf2f42f344d7b28c2b04300b39e68385da34a3a0dcff',0,'labor:en:prefix:out:ex','labor:en:latin-pivot:elaboratus',5816,159,'stage643_v30_english_primary_exact_historical_word_roles','from in- + elaborate'),
 ('12a8ff8afc8df3329a41e397219b320c5fdd10d369b1410cf7e41f4d2f4f3c04',0,'mov:en:prefix:out:ex','mov:en:french-pivot:emotion',744,129,'stage643_v42_exact_native_first_event_roles','meta- + emotion')]
for cid,si,old0,new0,i,rev,t,lit in specs:
 x,xh=get(T,'id=?',(cid,));h=x['slots'][si];s,l0,q,h0,se=h['source']
 ref=x['reference'];old=M+old0;m=M+new0; iid=f'et11:membership:{i}'
 args=(old,ref,se); wh='model=? AND reference=? AND reading=?'
 z,zh=get(t,wh,args);rr,=[y for y in x['all_prior_source_roles'] if y['model']==old and y['table']==t and y['key']==se]
 need(rr['sha256']==zh and z['classification']==rr['classification'] and not z['membership_admitted'])
 a,ah=get(O,'legacy_model=? AND revision=?',(old,rev));b,bh=get('membership','id=?',(iid,))
 need(a['authority']=='user_direct_correction' and a['exact_scope_routing'][iid]==m and c.execute('SELECT model_id FROM binding WHERE membership_id=?',(iid,)).fetchone()==(m,))
 if 'source' in z:
  u=z['source'];need((u['sha256'],u['line'],u['slot'],u['raw_sha256'],z['dictionary_sense'],z['dictionary_glosses'])==(s,l0,q,h0,se,h['glosses']))
  form=z['national_edge']; directional=z['proof']
 else:
  u=z.get('underlying_source') or z['projection_refs'][0]
  need((u['source_edition'],u.get('source_line',u.get('physical_line')),u.get('source_slot',u.get('slot')),u.get('source_row_sha256',u.get('raw_sha256')))==(s,l0,q,h0))
  need(u.get('source_sense',u.get('reading_key'))==se and u.get('source_glosses',u.get('glosses'))==h['glosses'])
  form=u.get('literal_formation') or u['source_literal_formation']; directional=u.get('review_reason') or u.get('reason') or u.get('editorial_reason')
 need(lit in form)
 note='The frozen source occurrence and outer formation are documented. Use the exact active owner partition; do not extend to other lexical senses or copy frequency.'
 if ref=='incorrectly\tadv':
  note+=' Both explicitly recorded outer-adverb analyses retain the correctus stem before inner-negative or adverbial material.'
 if ref=='incredibility\tnoun':
  note+=' Separate quality and entity senses; both use the same explicitly documented incredibilitas donor. The credulus stem of incredulity is not used.'
 if ref=='metaemotion\tnoun':
  note+=' Original printed history explicitly distinguishes inner stirring of feelings from mere movement. Existing emotional is a branch witness, not a same-POS synonym.'
 j=dict(historical_documentary_evidence=u,analysis_source=directional,retired_or_pre_split_model=old,active_owner_scope=iid,owner_revision=rev,formation=form,scope_note=note)
 R.append(row(cid,x,xh,h,m,j,[lock(T,'id=?',(cid,)),lock(t,wh,args),lock(O,'legacy_model=? AND revision=?',(old,rev)),lock('membership','id=?',(iid,)),lock('model','id=?',(m,))],si))
need(len(R)==9)
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False,additional_holds=eng['held']),sort_keys=True,ensure_ascii=False,indent=2))
