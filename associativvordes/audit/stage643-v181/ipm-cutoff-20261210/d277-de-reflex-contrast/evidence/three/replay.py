"""Immutable national EN archive and positive source count replay. No DB writes."""
import gzip,sqlite3,json,hashlib,sys,unicodedata,decimal
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='c6b72ba651b5353803b6ecc176dc30b2ef4c37d5c534fce4722b6c3a6e1125cb'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,where,args):
 x,=c.execute('select payload from stage643_'+t+' where '+where,args).fetchone()
 return json.loads(x),H(x)
def read(k):return json.loads(gzip.decompress((p/(k+'.json.gz')).read_bytes()))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=read('bnc'); L=read('dict'); U=read('uk')
lexrows={}
for h in L:lexrows[h['line']]=h
for row in c.execute("select payload from ipm_source where id=?",('en/bnc-clean2.lemmatized_spacy_ipm6.json',)):
 assert sha(app)==json.loads(row[0])['lock']['sha256']
app0=[(w,decimal.Decimal(str(v))) for i in json.loads(app.read_bytes()).values() for w,v in i.items()]
D0=decimal.Decimal; decimal.getcontext().prec=55
def up(x):return x.quantize(D0('.000000000001'),rounding=decimal.ROUND_CEILING)
def cat(x):return min(100,up(100*(1+x).ln()/D0(301).ln()))
R=('stage643_model_rank','stage643_working_rank')
A=('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')
Q='current_recorded_pool'
V='v181_reconciled_census'
MODEL='stage643:model:'
PEND=MODEL+'pend:en:latin-pivot:suspensio'; RUP=MODEL+'rup:en:latin-pivot:corruptio'; CED=MODEL+'ced:en:latin-pivot:decessor'
models={PEND:(MODEL+'pend:en:prefix:under:sub',[127],8810,43.698951313384015),
 RUP:(MODEL+'rup:en:prefix:intensive:con',[151],10063,43.72592523871254),
 CED:(MODEL+'ced:en:prefix:away:de',[155],2455,37.84450885851077)}
DNUM={
 'colposuspension':('colposuspens',['colpo'],True),
 'anticorruption':('anticorrupt',['anti'],True),
 'predecessory':('predecessory',[],False)}
ALT={PEND:{'suspendee':'pend:en:prefix:under:sub'},
 RUP:{w:'rup:en:prefix:intensive:con' for w in ('autocorrupt','corrupt practice','corrupter','corruptness')}|
 {'corruptibleness':'rup:en:latin-pivot:corruptibilis','incorruptibly':'rup:en:latin-pivot:corruptibilis','corruptress':None},
 CED:{}}
ALT_TYPED_SOURCE={'suspendee':'From suspend + -ee.', 'corrupt practice':'From corrupt + practice.', 'corruptness':'From corrupt + -ness.','corruptress':'From corruptor + -ess.'}
BARE={'colposuspension':'noun','autocorrupt':'noun','corrupt practice':'noun'}
I='s642:membership:ce359a15cad3dbaa7f26d9c4a5be9333842f3d804f302863be69f7c6c87d2935'
def cedural():
 def rec(tab,where,value):
  x,=c.execute('select payload from '+tab+' where '+where,(value,)).fetchone()
  return json.loads(x),H(x)
 ip,ih=rec('intake_identity','id=?',I); rr,rh=rec('residual','id=?',I)
 ll=ip['lexeme_id']; assert rr['word']==ip['word']=='cedural' and not rr['model_certified'] and not c.execute('SELECT 1 FROM binding WHERE membership_id=?',(I,)).fetchall()
 assert c.execute('select kind from ipm_scope where id=? order by kind',(I,)).fetchall()==[('admitted_unbound',),('fixed642',)]
 lk,lh=rec('ipm_lexeme','id=?',ll); f,fh=rec('stage643_frequency_replay','lexeme_id=?',ll)
 rows=c.execute('select source_id,ipm_lower,ipm_upper,lexical_point_ipm,evidence from ipm_lexeme_source where lexeme_id=? order by source_id',(ll,)).fetchall()
 assert len(rows)==4 and all(z[1]==0 and z[3] is None and not json.loads(z[-1])['conflicts'] for z in rows)
 di={x[0]:[x[1],x[2]] for x in rows}
 assert [x[1] for x in di.values()]==[None,0.,0.,.055796]
 cap=up((100+cat(D0('.055796')))/3);assert abs(cap-D0(str(lk['F'][1])))<D0('0.00000000001') and lk['F']==f['F'] and di==lk['IPM']==f['IPM']
 q,qh=get('exact_national_recorded_rosters_d258','rank_table=? AND model=?',('stage643_model_rank',MODEL+'ced:en:latin-pivot:recessio'))
 def walk(x):
  if isinstance(x,list):
   for j in x:yield from walk(j)
  elif isinstance(x,dict):
   if x.get('scope')==I and 'verified_source_intervals' in x:yield x
   else:
    for j in x.values():yield from walk(j)
 proofs=list(walk(q['proof']))
 d=dict(scope=I,lexeme=ll,word='cedural',intake_sha256=ih,residual_sha256=rh,ipm_scope_sha256=lh,replay_sha256=fh,
 range_F=lk['F'],verified_source_intervals=di,source_evidence_sha256={z[0]:H(z[-1]) for z in rows},new_membership_or_model=False)
 assert proofs and all(p==d for p in proofs)
 return dict(source_model_bound_SHA=qh,F=str(cap),ordinary_model_unknown=True,protected_exact_source_scope=d)
def census(ref):
 w,sep,pos=ref.partition('\t')
 if not sep:
  exact=[a for a in lexrows.values() if a['word']==w]
  assert len(exact)==1 and exact[0]['pos']==BARE[w] and len(exact[0]['senses'])==(3 if w=='corrupt practice' else 1)
  ref=w+'\t'+exact[0]['pos']
 i,pay=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.reference')=?", (ref,)).fetchone()
 v=json.loads(pay)
 x=lexrows.get(v['slots'][0]['source'][1]); uu=[]
 if x:
  assert x['word']==w and x['pos']==ref.split('\t')[1]
  assert len(x['senses'])==len(v['slots'])
  for ix,(z,s) in enumerate(zip(v['slots'],x['senses'],strict=True)):
   assert z['source'][1:]==[x['line'],ix,x['sha256'],s['id']]
   uu.append([ix,s['id'],s.get('glosses')])
 for z in v['slots']:
  for f in z.get('holds',[]):
   rr,hh=get(f['table'].removeprefix('stage643_'),'model=? AND reference=? AND reading=?',(f['model'],ref,f['key']))
   assert hh==f['sha256'] and not rr['membership_admitted']
 return dict(census_id=i,SHA=H(pay),reference=ref,slots=v['slots'],supplementary=v['supplementary_slots'],freeze_has_primary=x is not None,source_glosses=uu,forms=x['forms'] if x else None,formation=x['etymology_text'] if x else None)
def base_caps(w,ss):
 shell,split,usesplits=DNUM[w]
 b=B[w]
 ct=b['raw_shell_count']; adj=b['cooccurrence_upper_token_count'] if usesplits else 0
 pad=sum(v for t,v in app0 if shell in n(t))
 roles=[t for t in (shell if shell in U['targets'] else None,*split) if t]
 raw=sum(U['targets'][r]['raw_count'] for r in roles)
 approved=sum(U['targets'][r]['approved_count'] for r in roles)
 UK=up(D0(raw+approved)*10**6/1774340186) if raw else None
 excluded=set()
 if w=='predecessory':
  # Whole recorded adjective only. The broad BNC + UK shell is deliberately
  # padded with the entire distinct plural and other independently predictive
  # near spellings. Independent naked singular is not a recorded form.
  excluded={'predecessor'}
  broad=B['predecessory-wide'];ct=sum(v for t,v in broad['spellings'].items() if n(t) not in excluded)
  pad=sum(v for t,v in app0 if 'predecessor' in n(t) and n(t) not in excluded)
  adj=0; raw=sum(r[2] for r in U['targets']['predecessor']['raw_exact'] if n(r[1]) not in excluded)
  approved=sum(r[1] for r in U['targets']['predecessor']['approved_exact'] if n(r[0]) not in excluded)
  UK=up(D0(raw+approved)*10**6/1774340186) if raw else None
  roles=['predecessor broad, excluding only independent naked singular']
 assert ct+adj>0 or UK is not None
 BNC=up(D0(ct+adj)*10**6/95796123+pad) if ct+adj else None
 assert ss and len(ss)==2 and all(v[0]==0 and v[1] is not None for v in ss.values())
 sub=sum(D0(str(x[1])) for x in ss.values())/2;checks=None
 C=[BNC,UK,sub]
 F=up(sum(100 if v is None else cat(v) for v in C)/3)
 return dict(F=str(F),category_IPM=[None if x is None else str(x) for x in C],BNC_joined_native=ct,BNC_split_document_length_bound=adj,BNC_AP_IPM=str(pad),expanded_BNC_positive_excludes_non_alias_heads=sorted(excluded),UK_native=raw,UK_approved_padding=approved,UK_filters=roles,archived_source_caps=ss,read_only_subtitle_bound=checks)
out={}
for m,(o,revs,lex,floor) in models.items():
 ev=[get('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(o,i)) for i in revs]
 assert all(e['authority'] in ('user_direct_correction','documented_formative_split_user_methodology') for e,_ in ev)
 assert [e['exact_scope_routing'][f'et11:membership:{lex}'] for e,_ in ev if f'et11:membership:{lex}' in e['exact_scope_routing']]==[m]
 rr={}
 for rt in R:
  ao=[]; arch={}
  for e,eh in ev:
   a,b=e['original_rank'][rt];ao.append([H(a),H(b),json.loads(b)['recorded_competitors']])
  old=ao[0][2]
  assert all(t[2]==old for t in ao)
  allold=[]
  for t in A:
   a,ah=get(t+'_disposition','rank_table=? AND model=?',(rt,o));arch[t]=ah
   allold.extend(a['recorded_competitors'])
   assert all(x in a['recorded_competitors'] for x in old)
   if t==A[0]:srcarch={x['candidate']:{j:v for j,v in x['nonpoint_sources'].items() if 'hermit_' in j} for x in a['external_blocker_source_intervals']}
  def canon(xs):return sorted({tuple(x) for x in xs if x[0]!='prior:outside_open'})
  union=canon(allold+old)
  prior=[(i,x) for i,x in enumerate(old) if x[0]=='prior:outside_open']
  assert not prior
  named_internal=[list(x) for x in union if x[0]=='internal' and x[3]>=floor]
  intproof=None
  if named_internal:
   assert m==CED and named_internal==[['internal',I,100.,100.]]
   p0=cedural();assert D0(p0['F'])<D0(str(floor))
   intproof=dict(proof=p0,edges=named_internal)
  rank,rh=get(rt.removeprefix('stage643_'),'model=?',(m,));live,lh=get(Q,'rank_table=? AND model=?',(rt,m));legacy=c.execute('SELECT payload FROM stage643_'+Q+' WHERE rank_table=? AND model=?',(rt,o)).fetchone()
  oh=H(legacy[0]) if legacy else None
  assert bool(oh)==(m!=CED)
  if not oh:assert all(m1!=o for m1 in ev[-1][0]['exact_scope_routing'].values())
  assert rank['documented_representative']==f'et11:lexeme:{lex}' and live['representative_F_lower']==floor
  assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified']
  assert all(x['F'][1]<floor for x in rank['documented_candidates'] if x['lexeme']!=rank['documented_representative'])
  assert not rank['open_prior_competitors'] and not rank['open_internal_competitors']
  assert set((t[0],t[1],t[3]) for t in live['recorded_competitors'])<=set((t[0],t[1],t[3]) for t in union)
  routes={}; caps={}
  for tier,ref,u0,u1 in union:
   if u1<floor or tier=="internal":continue
   w=ref.partition('\t')[0]; cc=census(ref)
   if w in ALT[m]:
    target=MODEL+ALT[m][w] if ALT[m][w] else None
    if w in ALT_TYPED_SOURCE:
     assert ALT_TYPED_SOURCE[w] in cc['formation'] 
     assert all(z['status']=='prior_exact_scope_hold' or (w=='corrupt practice' and z['status']=='documented_formation_admission_separate' and z['model']==target) for z in cc['slots'])
     reason='Positive exact local formative contrast; protected scope not promoted or reassigned'
    else:
     assert all(z['status']=='documented_formation_admission_separate' and z['model']==target for z in cc['slots'])
     reason='Existing exact national formative contrast; no membership inference'
    routes[ref]=dict(census=cc,contrast_model_not_assignment=target,reason=reason)
    if w=='corruptress':
     routes[ref]['contrast']='Immediate corruptor + -ess lexical agent, not action noun corruptio. Preserve archive even with unrelated semantic synonym corrupter.'
   else:
    assert w in DNUM
    caps[ref]=dict(census=cc,arithmetic=base_caps(w,srcarch[ref]))
  rr[rt]=dict(archive=arch,live=[rh,lh,oh],owner_original=ao,full_original_roster=union,exact_competitor_contrasts=routes,range_proofs=caps,
            unmapped_legacy_prior_ordinal_rows=prior,protected_exact_internal_sibling_proof=intproof,named_all_strict=all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()),all_strict_by_analytical_scope=not prior and all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()))
 out[m]=dict(scoped_incumbent=lex,floor=floor,owner_pins=[(i,h) for i,(_,h) in zip(revs,ev)],ranks=rr)
print(json.dumps(dict(schema='interal-d275-english-three-recorded-rosters/1',source_sqlite_sha256=D,source_extracts={k:H(gzip.decompress((p/(k+'.json.gz')).read_bytes()).decode()) for k in ('bnc','uk','dict')},models=out,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
