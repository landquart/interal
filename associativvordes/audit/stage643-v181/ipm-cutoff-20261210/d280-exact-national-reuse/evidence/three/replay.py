"""Immutable national EN archive and positive source count replay. No DB writes."""
import gzip,sqlite3,json,hashlib,sys,unicodedata,decimal
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='6e80d524008e5893e671211aca3bd4e2c8c22620d897d2a4d27c8876ee0e18f2'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,where,args):
 x,=c.execute('select payload from stage643_'+t+' where '+where,args).fetchone()
 return json.loads(x),H(x)
def read(k):return json.loads(gzip.decompress((p/(k+'.json.gz')).read_bytes()))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=read('bnc')|read('more-bnc'); L=read('dict'); U=read('uk'); UU=read('more-uk')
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
JAC=MODEL+'jac:en:prefix:direction:in'; QUIS=MODEL+'quis:en:latin-pivot:inquisitio'; STRIG=MODEL+'strig:en:prefix:back:re'
models={JAC:(JAC,[143],5577,40.27623161718194),
 QUIS:(MODEL+'quis:en:prefix:direction:in',[126],9711,4.437696510272787)}
DNUM={
 'inquisitional':('inquisitional',[],False),
 'injectal':('injectal',[],False),'injectate':('injectate',[],False),'injectoral':('injectoral',[],False),
 'reinject':('reinject',['inject','injects','injected','injecting'],True),
 'superinject':('superinject',['super'],True)}
ALT={JAC:{},QUIS:{w:'quis:en:prefix:direction:in' for w in ('inquiree','inquirer','inquirist')}|
 {'inquisitee':'quis:en:latin-pivot:inquisitor','inquisitively':'quis:en:latin-pivot:inquisitivus'}}
BARE={'inquiree':'noun','inquirist':'noun'}
def census(ref):
 w,sep,pos=ref.partition('\t')
 if not sep:
  exact=[a for a in lexrows.values() if a['word']==w]
  assert len(exact)==1 and exact[0]['pos']==BARE[w] and len(exact[0]['senses'])==1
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
 b=B[w+'-literal'] if w in ('reinject','superinject') else B[w]
 ct=b['raw_shell_count']; adj=b['cooccurrence_upper_token_count'] if usesplits else 0
 pad=sum(v for t,v in app0 if shell in n(t))
 roles=[t for t in (shell if shell in U['targets'] else None,*split) if t]
 raw=sum((UU if t in split and w=='reinject' else U)['targets'][t]['raw_count'] for t in roles)
 approved=sum((UU if t in split and w=='reinject' else U)['targets'][t]['approved_count'] for t in roles)
 UK=up(D0(raw+approved)*10**6/1774340186) if raw else None
 excluded=set()
 if w in ('injectal','injectate','injectoral') and ct+adj==0:
  excluded={'inject','injects','injected','injecting','injection','injections','injector','injectors'}
  wide=B['inject-wide']
  ct=sum(v for t,v in wide['spellings'].items() if n(t) not in excluded)
  pad=sum(v for t,v in app0 if 'inject' in n(t) and n(t) not in excluded)
  assert ct>0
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
 assert set(e['exact_scope_routing'][f'et11:membership:{lex}'] for e,_ in ev if f'et11:membership:{lex}' in e['exact_scope_routing'])=={m}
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
   assert m==QUIS and len(named_internal)==3
   g,gh=get('v23_exact_protected_rank_scope_pruning','rank_table=? AND model=?',(rt,o))
   assert g['exact_removed_edges']==named_internal and g['original_hold_and_correct_model_untouched']
   assert {x['scope'] for x in g['proof']}=={x[1] for x in named_internal}
   assert all(x['correct_historical_model']==MODEL+'quis:en:latin-pivot:quaestio' and x['dictionary_edge'].endswith('+ questionnaire.') for x in g['proof'])
   g2,gh2=get('v23_exact_protected_rank_scope_pruning','rank_table=? AND model=?',(rt,MODEL+'quis:en:prefix:addition:ad'))
   assert g2['proof']==g['proof'] and g2['exact_removed_edges']==g['exact_removed_edges']
   intproof=dict(v23_SHA=gh,parallel_ad_SHA=gh2,proof=g['proof'],edges=named_internal)
  rank,rh=get(rt.removeprefix('stage643_'),'model=?',(m,));live,lh=get(Q,'rank_table=? AND model=?',(rt,m));legacy=c.execute('SELECT payload FROM stage643_'+Q+' WHERE rank_table=? AND model=?',(rt,o)).fetchone()
  oh=H(legacy[0]) if legacy else None
  assert oh
  if not oh:assert all(m1!=o for m1 in ev[-1][0]['exact_scope_routing'].values())
  assert rank['documented_representative']==f'et11:lexeme:{lex}' and live['representative_F_lower']==floor
  assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified']
  assert all(x['F'][1]<floor for x in rank['documented_candidates'] if x['lexeme']!=rank['documented_representative'])
  assert not rank['open_prior_competitors'] and not rank['open_internal_competitors']
  assert set((t[0],t[1],t[3]) for t in live['recorded_competitors'])<=set((t[0],t[1],t[3]) for t in union)
  routes={}; caps={}
  if m==JAC:
   prev,prevH=get('exact_national_recorded_rosters_d274','rank_table=? AND model=?',(rt,MODEL+'jac:en:latin-pivot:iniectio'))
   d=prev['proof'];assert prev['recorded_only'] and not prev['global_certified'] and not prev['coverage_complete'] and d['all_strict_by_analytical_scope']
   assert [list(x) for x in union]==d['full_original_roster']
  for tier,ref,u0,u1 in union:
   if u1<floor or tier=="internal":continue
   if m==JAC and ref in ('microinjection\tnoun','superinjection\tnoun'):
    z=d['range_proofs'][ref];current=census(ref)
    assert z['census']==current and any(x['model']==MODEL+'jac:en:latin-pivot:iniectio' for x in current['slots'])
    assert D0(z['arithmetic']['F'])<D0(str(floor))
    caps[ref]=dict(**z,reused_exact_cross_branch_bound_from=prevH)
    continue
   w=ref.partition('\t')[0]; cc=census(ref)
   if w in ALT[m]:
    target=MODEL+ALT[m][w] if ALT[m][w] else None
    assert all(z['status']=='documented_formation_admission_separate' and z['model']==target for z in cc['slots'])
    routes[ref]=dict(census=cc,contrast_model_not_assignment=target,reason='Positive exact local formative contrast; no membership inference')
   else:
    assert w in DNUM
    caps[ref]=dict(census=cc,arithmetic=base_caps(w,srcarch[ref]))
    if w=='inquisitional':
     assert cc['slots'][0]['model']==o and 'From inquisition + -al.' in cc['formation']
     caps[ref]['working_verbal_route_not_reused']='Exact source claims nominal inquisition + -al. Compare as potentially same branch and leave prior routing and admission unchanged.'

  rr[rt]=dict(archive=arch,live=[rh,lh,oh],owner_original=ao,full_original_roster=union,exact_competitor_contrasts=routes,range_proofs=caps,
            unmapped_legacy_prior_ordinal_rows=prior,protected_exact_internal_sibling_proof=intproof,named_all_strict=all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()),all_strict_by_analytical_scope=not prior and all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()))
 out[m]=dict(scoped_incumbent=lex,floor=floor,owner_pins=[(i,h) for i,(_,h) in zip(revs,ev)],ranks=rr)
blocked={}
for rt in R:
 q,qh=get(Q,'rank_table=? AND model=?',(rt,STRIG)); k,kh=get(rt.removeprefix('stage643_'),'model=?',(STRIG,))
 ar,ah=get('original_cap_model_disposition','rank_table=? AND model=?',(rt,STRIG)); xc=census('restrictor\tnoun');xo=census('restrictory\tadj')
 assert all(x['model']==STRIG for x in xc['slots']+xo['slots'])
 assert q['representative_F_lower']==0 and q['status']=='coverage_recheck_required' and not q['global_certified']
 ww,=k['documented_candidates'];assert ww['lexeme']=='et11:lexeme:11223' and not ww['typed_frequency'] and ww['F']==[0.,55.22410438403476]
 assert [r for r in q['recorded_competitors'] if r[1]=='restrictor\tnoun']==[['external','restrictor\tnoun',34.07761542477795,34.07761542477795]]
 zz,=c.execute('select payload from ipm_lexeme where id=?',(ww['lexeme'],)).fetchone(); zz0=json.loads(zz)
 cats={nm:up((sum(D0(str(zz0['categories'][q]['F'][1])) for q in zz0['categories'] if q!=nm))/3) for nm in zz0['categories']}
 assert cats['web']<D0('34.07761542477795') and cats['normative']<D0('34.07761542477795')
 blocked[rt]=dict(winner_word=ww,rankSHA=kh,poolSHA=qh,archiveSHA=ah,source_tableSHA=H(zz),full_archived=ar['recorded_competitors'],current_exact_bounds=q['recorded_competitors'],
                 exact_same_branch_held_rivals=[xc,xo],restrict_source_word_level_only=zz0['IPM'],maximum_2_categories_if_third_stays_zero={a:str(b) for a,b in cats.items()},closed=False)
print(json.dumps(dict(schema='interal-d278-english-two-rosters-one-gate/1',source_sqlite_sha256=D,source_extracts={k:H(gzip.decompress((p/(k+'.json.gz')).read_bytes()).decode()) for k in ('bnc','more-bnc','uk','more-uk','dict')},models=out,precise_STRIG_blocker=blocked,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
