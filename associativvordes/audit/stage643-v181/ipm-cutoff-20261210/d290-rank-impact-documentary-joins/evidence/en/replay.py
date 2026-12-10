"""Audit preserved child rosters after documentary-only overlays. No SQL writes."""
import hashlib,json,sqlite3,sys,decimal
from pathlib import Path
src=Path(sys.argv[1]);here=Path(__file__).parent
def sha(f):
 with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='70fcf602e58bd8f3dca46d5922677fda205d36faade1c14a283820fb90c45a5a';D=sha(src)  # Outer apply enforces exact parent pins.
con=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);con.execute('pragma query_only=ON')
def p(t,w,args):
 x,=con.execute('select payload from '+t+' where '+w,args).fetchone();return json.loads(x),H(x)
q='stage643_current_recorded_pool'
lanes=('stage643_model_rank','stage643_working_rank')
m=lambda x:'stage643:model:'+x
ns='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
a='stage643_exact_national_recorded_rosters_d269'; b='stage643_exact_securitas_frozen_roster_d206'; c='stage643_exact_national_recorded_rosters_d273'
cases=[
 ('aberrational\tadj','8adeca2037fc28f90945ccd26ba9af9e0b49eb4710a55c55e93fca658f2b0fbb',370,288,a,m('err:en:latin-pivot:aberratio'),m('err:en:prefix:away:ab'),3935,['aberrational']),
 ('hydrosecurity\tnoun','40c57cbefc26aecb10398381c6503acec9156af415695fdc414f85fc8ea5f240',1408817,286,b,m('cur:en:latin-pivot:securitas'),m('cur:en:prefix:apart:se'),3337,['hydrosecurity','hydrosecurities']),
 ('interrecognition\tnoun','eb4bb422077d1076ce7481466d841c62c32135a2dd0ccb4b22a994669c8363ac',1398526,287,c,m('cogn:en:latin-pivot:recognitio'),m('cogn:en:prefix:back:re'),2859,['interrecognition','interrecognitions'])]
ss=here/'subtitles.json';S=json.loads(ss.read_bytes()); assert set(S)=={'2016','2018'}
decimal.getcontext().prec=55; d=decimal.Decimal
def D0(v):return d(str(v))
def up(x):return x.quantize(d('.000000000001'),rounding=decimal.ROUND_CEILING)
def cat(x):return d(100) if x is None else min(d(100),up(100*(1+x).ln()/d(301).ln()))
rows=[]
for ref,key,line,rev,T,model,parent,winner,heads in cases:
 word=ref.split('\t')[0]; winner='et11:lexeme:'+str(winner)
 ce,ceh=p('stage643_v181_reconciled_census','id=?',(key,));xyz,=ce['slots']; ex=xyz['source']
 assert ce['reference']==ref and ex[:3]==[ns,line,0] and not xyz['holds']
 doc,doch=p(f'stage643_v{rev}_national_formation_scope_overlay','census_id=? and source_slot=0',(key,))
 assert doc['reference']==ref and doc['source']==ex and not(doc['membership_admitted'] or doc['frequency_changed'] or doc['rank_changed']) and doc['proposed_model']==model
 assert doc['disposition']==('bounded_formation_subreading_only' if T==c else 'exact_formation_documented_admission_separate')
 v=[]; sw={}
 for yr,e in S.items():
  u=[]
  for h in heads:
   r=e['targets'][h]
   z=sum(x[2] for x in r['joined_raw'])+sum(x[2] for x in r['joined_approved'])+sum(min(w+y,x+z) for _,_,w,x,y,z in r['splits'])
   assert z==r['physical_upper'] and z>0
   u.append(d(str(r['upper_IPM'])))
  sw[yr]={'expanded_upper_IPM':str(sum(u)), 'editions_raw_SHA':e['raw_sha'], 'approved_SHA':e['approved_sha']}
  v.append(sum(u))
 sc=sum(v)/2
 for lane in lanes:
  live,lh=p(q,'rank_table=? and model=?',(lane,model));leg,legh=p(q,'rank_table=? and model=?',(lane,parent))
  r,rh=p(lane,'model=?',(model,))
  assert not live['coverage_complete'] and not live['global_certified'] and not r['global_certified'] and not r['coverage_complete']
  assert winner==r['strict_representative_within_documented_and_recorded_residual_pool']==live['strict_recorded_representative']
  assert not any(word==x[1].split('\t')[0] for x in live['recorded_competitors'])
  ar,arh=p(T,'rank_table=? and model=?',(lane,model));assert ar['winner']==winner and ar['F'][0]==live['representative_F_lower']
  floor=D0(ar['F'][0]); archive_top=D0(ar['maximum_possible_F']); assert floor>archive_top
  if T==a:
   proof=ar['proof']['inherited_archive_roster']
   h=ar['proof']['exact_heads_and_protected_senses'][ref]
   assert (h['SHA'],h['census_SHA'],h['census'],h['sense'][0])==(ex[3],ceh,key,ex[-1])
   z=proof['bounds'][ref];oldF=D0(z['F_upper_even_if_UK_double_padded']); B=D0(z['BNC_IPM_upper']); U=D0(z['UK_IPM_upper']);Ud=D0(z['UK_if_also_double_padded'])
   stress2=up((cat(B)+cat(Ud)+cat(sc))/3); assert stress2>floor and proof['all_original_records']
   old=proof['all_original_records']
   flag='Pinned D269 UK preimage overlap 2851 required only in simultaneous all-split subtitle stress; double-padding its known overlap would exceed floor. Exact prior D269 already used fully duplicate-padded UK with original subtitle locks.'
  elif T==b:
   assert ar['census_pins'][ref]==[key,ceh]
   old=ar['archive_all'];oldF=max(D0(x[3]) for x in old if x[1].split('\t')[0]==word)
   B=U=stress2=None;flag='D206 was archived source-limit arithmetic (inherited zero subtitle, BNC and UK unknown), not an independently measured typed F. New subtitle physical envelope supersedes inherited zero for this counterfactual stress; BNC and UK remain unconstrained and charged at maximum.'
  else:
   proof=ar['proof']; z=proof['range_proofs'][ref]; h=z['census']
   assert h['census_id']==key and h['SHA']==ceh and h['slots'][0]['source']==ex
   assert h['forms']==[{'form':'inter-recognition','tags':['alternative']}] and not doc['whole_head_formation_claimed']
   old=proof['full_original_roster']; oldF=D0(z['arithmetic']['F'])
   B,U=map(D0,z['arithmetic']['category_IPM'][:2]);stress2=None;flag='D273 BNC grouped variant includes recognition and recognitions under documented inter+recognition boundary, UK charges all physical inter-prefix standalone tokens independent of base singular/plural. New subtitle stress also charges all other one-cut variants. Only the exact reciprocal/collective acknowledgement subreading has a documentary overlay, and no new whole-head conclusion.'
  oldrows=[(n,x) for n,x in enumerate(old) if x[1].split('\t')[0]==word]
  legrows=[(n,x) for n,x in enumerate(leg['recorded_competitors']) if x[1].split('\t')[0]==word]
  assert oldrows and legrows and any(x[1]==ref for _,x in oldrows) and any(x[1]==ref for _,x in legrows)
  if T==b:assert {x[1] for _,x in oldrows}=={word,ref}
  stress=up((cat(B)+cat(U)+cat(sc))/3)
  assert max(stress,oldF)<floor
  rows.append(dict(census_id=key,source=ex,exact_reference=ref,overlay_rev=rev,overlay_SHA=doch,model=model,rank_table=lane,active_rank_SHA=rh,active_pool_SHA=lh,predecessor_pool_SHA=legh,archival_comparison_table=T,archival_comparison_SHA=arh,original_named_edges=oldrows,current_predecessor_named_edges=legrows,confirmed_recorded_representative=winner,incumbent_F_lower=str(floor),old_recorded_full_pool_upper_F=str(archive_top),old_exact_upper_F=str(oldF),stress_BNC_IPM_upper=None if B is None else str(B),stress_UK_IPM_upper=None if U is None else str(U),new_conservative_subtitle_upper_IPM=str(sc),subtitle_stress_sources=sw,subtitles_stress_upper_F=str(stress),subtitle_stress_upper_F_if_UK_double_padded=None if stress2 is None else str(stress2),effect='exact scope cannot overtake incumbent under pinned proof and independent subtitle stress; no change to global coverage',source_notes=flag))
assert len(rows)==6
print(json.dumps(dict(parent_SQLite_SHA=D,records=rows,new_subtitle_receipt_SHA=sha(ss),rank_changes=0,member_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
