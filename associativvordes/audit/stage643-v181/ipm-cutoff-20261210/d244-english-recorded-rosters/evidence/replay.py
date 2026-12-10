"""Reopen three exact English predecessor rosters in D243, read-only."""
import hashlib,json,math,sqlite3,sys
from pathlib import Path
src, prelim=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pin='306313aa023a8730c52d3595ed03d734d10215fc8d93dcd6710ba6fd8535119b'
assert sha(src)==pin
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+i+'_disposition' for i in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
O='stage643_owner_postroot_batch_model_split'
V='stage643_v181_reconciled_census'
Q='stage643_current_recorded_pool'
S='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
M='stage643:model:'
R=('stage643_model_rank','stage643_working_rank')
P0='stage643_national_competitor_evidence'
JJ='stage643_v57_exact_classical_form_and_location_cohorts'
E={
'ejectable\tadj':(297906,[0],[(P0,'From eject + -able.')]),
'ejectable\tnoun':(297907,[0],[(JJ,'From eject + -able.')]),
'ejective\tadj':(38070,[0],[(P0,'From eject + -ive.')]),
'ejective\tnoun':(38071,[0],[(JJ,'From eject + -ive.')]),
'ejectment\tnoun':(245223,[0,1],[('stage643_v46_exact_specialist_legal_and_german_source_roles','From eject + -ment.'),('stage643_v98_exact_port_jac_and_formalis','Exact general noun of action: casting out is ejection')])}
cases={'ejection':('jac:en:latin-pivot:ejectio','jac:en:prefix:out:ex',128,5580,6),
'prediction':('dic:en:latin-pivot:praedictio','dic:en:prefix:before:prae',126,3659,11),
'inscription':('scrib:en:latin-pivot:inscriptio','scrib:en:prefix:direction:in',130,469,3)}
g={x['word']:x for x in json.loads(prelim.read_text())}
def owner(i):
 r=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.id=?',(f'et11:membership:{i}',)).fetchone()
 a,b,s,mo,p0=r;x=json.loads(p0)
 return dict(scope=a,lexeme=b,sense=s,model=mo,word=x['word'],gloss=x['gloss'],sha256=H(p0))
def census(ref):
 r,=c.execute('select id,payload from '+V+' where json_extract(payload,\'$.reference\')=?',(ref,)).fetchall();i,x=r;d=json.loads(x)
 assert not d['supplementary_slots'] and all(s['source'][0]==S for s in d['slots'])
 return i,H(x),d
def resource(t,ref,find):
 x,=[x for x, in c.execute('select payload from '+t+' where reference=?',(ref,)) if find in json.dumps(json.loads(x),ensure_ascii=False)]
 return json.loads(x),[t,H(x)]
models=[];proposed=[]
for w,(new0,old0,rev,mid,n0) in cases.items():
 m,old=M+new0,M+old0
 pre=g[w]; floor=pre['floor']
 assert (pre['model'],pre['old'],pre['revision'],pre['archive_count'])==(m,old,rev,n0)
 assert not pre['archived_above_floor_missing_from_owner']
 ev,eh=p(O+'_history','legacy_model=? and revision=?',(old,rev))
 (cnt,),=c.execute('select count(*) from '+O+'_history where legacy_model=?',(old,)).fetchall();assert cnt==1
 assert not c.execute('select payload from '+O+' where legacy_model=?',(old,)).fetchall()
 assert ev['authority']=='user_direct_correction' and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
 winner=owner(mid); assert winner['model']==m and ev['exact_scope_routing'][winner['scope']]==m
 current_partition={k:owner(k.split(':')[-1]) for k in sorted(ev['exact_scope_routing'])}
 assert all(ev['exact_scope_routing'][k]==v['model'] for k,v in current_partition.items())
 rows=[]; base_edges=None; upper_records=[]
 for rank in R:
  z,rp=p(rank,'model=?',(m,));live,qp=p(Q,'rank_table=? and model=?',(rank,m))
  assert len(z['documented_candidates'])==1 and z['documented_candidates'][0]['F']==[floor,floor] and z['documented_candidates'][0]['typed_frequency']
  assert z['documented_representative']==live['documented_representative']==winner['lexeme']
  assert not any(z[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors','global_certified','coverage_complete'))
  assert live['status']=='coverage_recheck_required' and not live['recorded_competitors'] and not live['unbounded_or_overlapping_recorded_competitors']
  assert floor==live['representative_F_lower']
  er,eq=ev['original_rank'][rank]; oldq=json.loads(eq)
  a=[]
  for t in A:
   b,bh=p(t,'rank_table=? and model=?',(rank,old))
   es=b['recorded_competitors']; assert len(es)==n0
   if base_edges is None:base_edges=es
   assert es==base_edges
   a.append([t,bh])
   if t==A[0]:upper_records.append(b['external_blocker_source_intervals'])
  assert [x for x in base_edges if x[0]=='external']==oldq['recorded_competitors'] and len(oldq['recorded_competitors'])==pre['owner_count']
  rows.append(dict(rank_table=rank,model=m,winner=winner['lexeme'],F_lower=floor,live_rank_sha256=rp,live_q_sha256=qp,owner_event_sha256=eh,
    archived_ranks=a,owner_original_rank_sha256=H(er),owner_original_pool_sha256=H(eq)))
 assert upper_records[0]==upper_records[1]
 over=[edge for edge in base_edges if edge[-1]>=floor]
 assert sorted(x[1] for x in over)==sorted(x[0][1] for x in pre['routed'])+[] or sorted(x[1] for x in over)==sorted([x[0][1] for x in pre['routed']]+[x[1] for x in pre['pending']])
 docs={}
 for e,tag,cid,dst in pre['routed']:
  ref=e[1];i,h,d=census(ref)
  assert i==cid and d['v181_whole_typed_model']==dst==old and e in over
  assert all(s['status']=='documented_formation_admission_separate' and s['proofs'] for s in d['slots'])
  q=dict(census=i,sha256=h,exact_slots=[list(s['source']) for s in d['slots']],glosses=[s['glosses'] for s in d['slots']],alternative_branch=dst)
  if w=='ejection':
   line,indices,wit=E[ref];assert [s['source'][1:3] for s in d['slots']]==[[line,ix] for ix in indices]
   q['independent_exact_evidence']=[resource(t,ref,msg)[1]+[msg] for t,msg in wit]
   assert owner(5579)['model']==old and owner(5579)['word']=='eject'
   q['owner_anchor']=owner(5579)
  docs[ref]=q
 if w=='ejection':
  assert not pre['pending'] and set(docs)==set(E)
  assert [x[1] for x in base_edges if x[-1]<floor]==['ejector\tnoun']
  for row in rows:
   proposed.append(row|dict(proof_scope='exact_archive_owner_census_recorded_only',coverage_complete=False,global_certified=False,
            maximum_comparable_recorded_F=3.9596672145508514,other_routes=list(docs)))
  ht=None
 else:
  z,=pre['pending'];ref=z[1];i,h,d=census(ref)
  assert len(d['slots'])==1 and d['slots'][0]['status']=='prior_exact_scope_hold'
  ob,=[e for e in upper_records[0] if e['candidate']==ref]
  assert sorted(map(str,ob['nonpoint_sources'].values()))==sorted(map(str,[[0,None],[0,None],[0,0.0],[0,0.0]]))
  if w=='prediction':
   assert d['slots'][0]['source'][1:3]==[137245,0]
   x,link=resource('stage643_v42_exact_native_first_event_roles',ref,'hold:unproved_prefix_substitution_first_event_hold')
   basis='Unresolved native prefix substitution, not inherited prae-dictio; exact historical record deliberately did not assign route.'
  else:
   assert d['slots'][0]['source'][1:3]==[316482,0]
   x,link=resource('stage643_v59_exact_moderation_and_model_cohorts',ref,'That can be inscribed; whose vertices all lie on a sphere.')
   assert 'not-comparable' in x['underlying_source']['tags'] and 'engrave' in owner(486)['gloss']
   basis='Frozen geometrical use has a distinct exact archive hold; lexical inscribe + -able is not permission to transfer the owner engraving sense or close all documentary scope.'
  C=math.log(301)/100
  ht=dict(exact_ref=ref,frozen_slot=d['slots'][0]['source'],archive_row=z,source_intervals=ob['nonpoint_sources'],
   active_gate=basis,census_id=i,census_sha256=h,source_role=link,
   sole_BNC_or_web_upper_strict_IPM=math.expm1((3*floor-100)*C) if 3*floor>100 else None,
   joint_unsaturated_factor_product_must_be_less_than=math.exp(3*floor*C),
   conditional_math='Archived zero subtitle caps; (1+BNC upper)×(1+UK upper)<bound when both finite scores unsaturated, else use capped log scores.')
 models.append(dict(model=m,predecessor=old,winner=winner,owner_revision=rev,owner_partitions=current_partition,rank_rows=rows,all_exact_archive_edges=base_edges,other_documented_branches=docs,pending=ht))
print(json.dumps(dict(schema='interal-d243-en-next-owner/1',D243=pin,DB_writes=0,proposed_rank_only_rows=proposed,models=models,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
