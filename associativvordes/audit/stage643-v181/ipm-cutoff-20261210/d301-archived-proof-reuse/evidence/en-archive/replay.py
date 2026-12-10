"""Materialize earlier exact archived evidence without re-research or model/rank changes."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
M='stage643:model:'
T='stage643_v181_reconciled_census'; V='stage643_v300_effective_scope_formation'
plans=[
 ('ddb1da394b78f12d15720684a2095bef6d29ef1d473e7bc7649963f29abfeb02',3,'conformer\tnoun','form:en:prefix:together:con',4403,'documented_exact_person_who_complies_role'),
 ('a48c7926899c60c8ac6edf1bb1605701bbe895b3609d188fb6fb29788c6a7d59',0,'intervenor\tnoun','ven:en:prefix:between:inter',1016,'documented_exact:original_parent_semantic_branch_source_role'),
 ('cce1fcdccf24616dfe129df2477aff3f95c1f93c50c6fa42d0f96eae8d785cf4',2,'undated\tadj','da:en:latin-pivot:data',3402,'exact_separate_unda_branch_never_whole_typed_exclusion')]
def role_exact(x,s,m,kind):
 rr,=[z for z in x['all_prior_source_roles'] if z['key']==s['source'][-1] and z['classification']==kind and z['model']==m]
 where='model=? AND reference=? AND reading=?';args=[m,x['reference'],rr['key']]
 hist,hh=p(rr['table'],where,args)
 assert hh==rr['sha256'] and hist['classification']==kind and not hist['membership_admitted'] and not hist['frequency_changed'] and not hist['rank_changed']
 return hist,[rr['table'],where,args,hh]
out=[]
for cid,k,ref,suffix,i,kind in plans:
 m=M+suffix;x,xh=p(T,'id=?',(cid,));s=x['slots'][k];raw=s['source'];assert x['reference']==ref and s['status']=='undecided' and not s['holds'] and not s['model'] if 'model' in s else x['reference']==ref and s['status']=='undecided' and not s['holds']
 assert c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
 hist,hr=role_exact(x,s,m,kind)
 neg=ref=='undated\tadj';detail={}
 if ref=='conformer\tnoun':
  u=hist['underlying_source']
  matches=[(r['native_head'],ss) for r in u['exact_roles'] for ss in r['exact_frozen_slots'] if ss['id']==raw[-1]]
  (h,t),=matches
  assert [h['line'],t['slot'],h['raw_sha256'],t['id']]==raw[1:] and t['glosses']==s['glosses']
  assert u['active_anchor_scope_not_replaced']['record']['id']=='et11:membership:4403'
  detail={'exact_public_locators':u['independent_public'],'keeps_chemistry_as_prior_holds':True}
 elif ref=='intervenor\tnoun':
  for pp in hist['projection_refs']:
   assert [pp[z] for z in ('source_edition','source_line','source_slot','source_row_sha256','source_sense')]==raw and pp['source_glosses']==s['glosses'] and 'From intervene + -or.' in pp['literal_formation'] and pp['no_equivalent_active_sense_implied']
   assert any('a person who assumes a part in a suit between others'==f['verified_source_locator'] for f in pp['independent_base_proof'])
  detail={'cross_family_scope_not_changed':True,'exact_legal_witnesses':[pp['independent_base_proof'] for pp in hist['projection_refs']]}
 else:
  u=hist['underlying_source']
  j,=u['all_original_slots']
  assert [u['physical_line'],u['slot'],u['reading_key']]==[raw[1],raw[2],raw[4]] and j['gloss']==u['glosses']==s['glosses'] and 'Latin undatus, undare, unda.' in u['reason'] and u['no_rank_frequency_membership_or_whole_head_change']
  other=x['slots'][:2];assert all(t['source'][1]==55214 for t in other)
  detail={'no_bare_ref_pruning':True,'analysis':u['reason'],'physical_witnesses':u['sources']}
 mid=f'et11:membership:{i}'
 w,wh=p('membership','id=?',(mid,));model,mh=p('model','id=?',(m,))
 assert model['family']==w['family']==x['family'] and c.execute('SELECT model_id FROM binding WHERE membership_id=?',(mid,)).fetchone()==(m,)
 proof=dict(exact_prior_evidence_reuse=True,prior_role=hr[0],exact_prior_scope_SHA=hr[3],source_glosses=s['glosses'],other_readings_unchanged=True,old_comparators_untouched=True,role_detail=detail)
 proof.update(detail if neg else {})
 out.append(dict(census_id=cid,census_sha256=xh,source=raw,view_slot=k,raw_glosses=s['glosses'],family=x['family'],language='en',reference=ref,proposed_model=None if neg else m,
  disposition='documented_different_branch_from_target_family' if neg else 'exact_formation_documented_admission_separate',proof=proof,
  locks=[[T,'id=?',[cid],xh],['membership','id=?',[mid],wh],['model','id=?',[m],mh],hr],membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
print(json.dumps(dict(records=out,held_archival_evidence=[
 {'reference':'self-interruption\tnoun','family':'rup','reason':'V28 fixed historical two native paths self + interruption OR self-interrupt + -ion when they shared the bare inter model. Owner repartition left active interrupt in inter- and interruption in interruptio. Validity in second family INTER unchanged; possible different first postroot donor in RUP needs native directional disambiguation.'},
 {'reference':'fine\tverb','family':'fin','reason':'V106 documented punishment derivation from noun fine, medieval nominal finis; no fresh authority to transfer to finio kept for finish/cease.'},
 {'reference':'instructor\tnoun','family':'struct','reason':'Old V61 exact Latin instructor word supports the native teaching sense; older bare in competitor cannot determine whether instructor -tor forms a distinct postroot model; existing instruct and instruction are separate.'},
 {'reference':'attributer\tnoun and attributable\tadj','family':'tribu','reason':'V53 exact ascription not enough to transfer obsolete broad ad to current nominal attributum or attribution. The underlying verb attribute from attributus is not simply the French/English noun attribute frequency.'}
]),sort_keys=True,ensure_ascii=False,indent=2))
