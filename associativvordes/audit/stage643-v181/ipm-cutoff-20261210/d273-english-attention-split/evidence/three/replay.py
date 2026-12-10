"""Immutable national EN archive and positive source count replay. No DB writes."""
import gzip,sqlite3,json,hashlib,sys,unicodedata,decimal
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='b9db51cfe95a553f00e66c8ea0082d0bfcc94c47a16db566939ee1d64bea15b2'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,where,args):
 x,=c.execute('select payload from stage643_'+t+' where '+where,args).fetchone()
 return json.loads(x),H(x)
def read(k):return json.loads(gzip.decompress((p/(k+'.json.gz')).read_bytes()))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=read('bnc')|read('more-bnc'); L=read('dict')+read('more-dict'); U=read('uk')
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
COG=MODEL+'cogn:en:latin-pivot:recognitio'; VEN=MODEL+'ven:en:latin-pivot:conventio'; EXT=MODEL+'tend:en:latin-pivot:extensus'
models={
 COG:(MODEL+'cogn:en:prefix:back:re',[126],2859,58.87785955413201),
 VEN:(MODEL+'ven:en:prefix:together:con',[127,149],997,59.37998633322323),
 EXT:(MODEL+'tend:en:prefix:outward:ex',[129],11847,56.51085358144895)}
DNUM={
 'nonrecognition':('nonrecognit','non',False),'rerecognition':('rerecognit','re',False),
 'interrecognition':('interrecognit','inter',False),'recognitional':('recognitional',None,False),
 'recognitory':('recognitory',None,True),'conventioneer':('conventioneer',None,False),
 'teleconvention':('teleconvent','tele',False),'superextensive':('superextens','extensive',False),
 'ultraextensive':('ultraextens','ultra',False)}
ALT={COG:{w:'cogn:en:prefix:back:re' for w in ('derecognize','misrecognize','recognizability','recognizableness','underrecognize','unrecognizably')},
 VEN:{'convenientness':'ven:en:latin-pivot:conveniens','covener':'ven:en:latin-pivot:conventus','covenstead':'ven:en:latin-pivot:conventus'},
 EXT:{'extensionless':'tend:en:latin-pivot:extensio','hyperextend':'tend:en:prefix:outward:ex','hyperextensible':'tend:en:prefix:outward:ex','inextensible':'tend:en:prefix:outward:ex','re-extend':'tend:en:prefix:outward:ex'}}
ALT_TYPED_SOURCE={'recognizability':'From recognize + -ability.', 'covener':'From coven + -er.', 'covenstead':'From coven + stead', 'extensionless':'From extension + -less.', 'hyperextend':'From hyper- + extend.'}
def census(ref):
 w,sep,pos=ref.partition('\t')
 if not sep:
  assert w=='teleconvention'
  exact=[a for a in lexrows.values() if a['word']==w]
  assert len(exact)==1 and exact[0]['pos']=='noun' and len(exact[0]['senses'])==2
  ref=w+'\tnoun'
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
 shell,split,ukonly=DNUM[w]
 b=B[w]; ct=b['raw_shell_count']; adj=b['cooccurrence_upper_token_count'] if split else 0
 pad=sum(v for t,v in app0 if shell in n(t))
 assert ukonly or (ct+adj)>0
 BNC=None if ukonly else up(D0(ct+adj)*10**6/95796123+pad)
 roles=[t for t in (shell if shell in U['targets'] else None,split) if t]
 raw=approved=0
 if shell=='superextens':
  roles=[] # Unknown UK, since its fused shell was not independently replayed.
 elif roles:
  raw=sum(U['targets'][r]['raw_count'] for r in roles)
  approved=sum(U['targets'][r]['approved_count'] for r in roles)
 UK=up(D0(raw+approved)*10**6/1774340186) if raw else None
 if ukonly:
  # No positive exact original. Charge every broader recognit row except the
  # independently attested basic noun recognition(s), not a spelling of
  # the -ory adjective. Thus support remains positive without an absence-zero.
  R0=U['targets']['recognit']
  excluded={'recognition','recognitions'}
  raw=sum(int(r[2]) for r in R0['raw_exact'] if n(r[1]) not in excluded)
  approved=sum(int(r[1]) for r in R0['approved_exact'] if n(r[0]) not in excluded)
  assert raw>0
  UK=up(D0(raw+approved)*10**6/1774340186);roles=['recognit excluding exact base noun recognition(s)']

 assert ss and len(ss)==2 and all(v[0]==0 and v[1] is not None for v in ss.values())
 S=sum(D0(str(x[1])) for x in ss.values())/2
 C=[BNC,UK,S]
 F=up(sum(100 if v is None else cat(v) for v in C)/3)
 return dict(F=str(F),category_IPM=[None if x is None else str(x) for x in C],BNC_joined_native=ct,BNC_split_document_length_bound=adj,BNC_AP_IPM=str(pad),UK_native=raw,UK_approved_padding=approved,UK_filters=roles,archived_source_caps=ss)
out={}
for m,(o,revs,lex,floor) in models.items():
 ev=[get('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(o,i)) for i in revs]
 assert all(e['authority']=='user_direct_correction' for e,_ in ev)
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
  def canon(xs):return sorted({tuple(x) for x in xs})
  union=canon(allold+old)
  rank,rh=get(rt.removeprefix('stage643_'),'model=?',(m,));live,lh=get(Q,'rank_table=? AND model=?',(rt,m));original,oh=get(Q,'rank_table=? AND model=?',(rt,o))
  assert rank['documented_representative']==f'et11:lexeme:{lex}' and live['representative_F_lower']==floor
  assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified']
  assert all(x['F'][1]<floor for x in rank['documented_candidates'] if x['lexeme']!=rank['documented_representative'])
  assert not rank['open_prior_competitors'] and not rank['open_internal_competitors']
  assert set((t[0],t[1],t[3]) for t in live['recorded_competitors'])<=set((t[0],t[1],t[3]) for t in union)
  routes={}; caps={}
  for tier,ref,u0,u1 in union:
   if u1<floor:continue
   w=ref.partition('\t')[0]; cc=census(ref)
   if w in ALT[m]:
    target=MODEL+ALT[m][w]
    if w in ALT_TYPED_SOURCE:
     assert ALT_TYPED_SOURCE[w] in cc['formation'] and all(z['status']=='prior_exact_scope_hold' for z in cc['slots'])
     reason='Frozen exact positive donor contrast; protected scope not promoted or reassigned'
    else:
     assert all(z['status']=='documented_formation_admission_separate' and z['model']==target for z in cc['slots'])
     reason='Existing exact national donor contrast; no membership inference'
    routes[ref]=dict(census=cc,contrast_model_not_assignment=target,reason=reason)
    if w in ('covener','covenstead'):
     routes[ref]['contrast_model_not_assignment']=None
     routes[ref]['donor_contrast']='Explicit immediate English coven + suffix or noun; two independent histories for coven lead either through medieval covent < conventus or through Scots covine from convenire. Neither path passes convention < conventio. Carrier uncertainty and both prior holds stay unchanged.'
     routes[ref]['donor_sources']=['https://www.ahdictionary.com/word/search.html?q=coven','https://anglo-norman.net/entry/covent_1','https://www.oxfordlearnersdictionaries.co.uk/definition/english/coven','https://dsl.ac.uk/entry/snd00066749']
   else:
    assert w in DNUM
    caps[ref]=dict(census=cc,arithmetic=base_caps(w,srcarch[ref]))
  rr[rt]=dict(archive=arch,live=[rh,lh,oh],owner_original=ao,full_original_roster=union,exact_competitor_contrasts=routes,range_proofs=caps,
            all_strict_by_analytical_scope=all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()))
 out[m]=dict(scoped_incumbent=lex,floor=floor,owner_pins=[(i,h) for i,(_,h) in zip(revs,ev)],ranks=rr)
print(json.dumps(dict(schema='interal-d271-english-three-recorded-rosters/1',source_sqlite_sha256=D,source_extracts={k:H(gzip.decompress((p/(k+'.json.gz')).read_bytes()).decode()) for k in ('bnc','more-bnc','uk','dict','more-dict')},models=out,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
