"""Immutable national EN archive and positive source count replay. No DB writes."""
import gzip,sqlite3,json,hashlib,sys,unicodedata,decimal
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='60c8fb18750f88fd54595e8323db6bd2b8dc4bbb55922551a4aacc96f8516715'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,where,args):
 x,=c.execute('select payload from stage643_'+t+' where '+where,args).fetchone()
 return json.loads(x),H(x)
def read(k):return json.loads(gzip.decompress((p/(k+'.json.gz')).read_bytes()))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=read('bnc')|read('more-bnc'); L=read('dict'); U=read('uk')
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
JAC=MODEL+'jac:en:latin-pivot:rejectio'; VOC=MODEL+'voc:en:prefix:forward:pro'; VERT=MODEL+'vert:en:prefix:away:dis'
models={JAC:(MODEL+'jac:en:prefix:back:re',[128],5582,38.97601964681215),
 VOC:(VOC,[147],12673,45.878485763506575),
 VERT:(VERT,[136,151],12478,38.9989882113007)}
DNUM={
 'antirejection':('antireject',['anti'],True),
 'rejectionism':('rejectionis',[],False),
 'bronchoprovocation':('bronchoprovoc',['broncho'],True),
 'provocable':('provocab',[],False)}
ALT={JAC:{w:'jac:en:prefix:back:re' for w in ('bandreject','rejectate','rejecter','rejectful')}|{'rejectaneous':None},
 VOC:{'provocativeness':'voc:en:latin-pivot:provocativus'},VERT:{}}
ALT_TYPED_SOURCE={'bandreject':'From band + reject.','rejectate':'From reject + -ate','rejectaneous':'Borrowed from Latin reiectāneus.'}
BARE={'rejectaneous':'adj','antidiversity':'adj','diversicrat':'noun','psychodiversity':'noun'}
def census(ref):
 w,sep,pos=ref.partition('\t')
 if not sep and w=='rejectaneous':
  x0=[a for a in lexrows.values() if a['word']==w]
  x,=x0;assert x['pos']=='adj' and len(x['senses'])==1 and x['line']==502253
  z,=x['senses']
  return dict(reference=ref,source_glosses=[[0,z['id'],z['glosses']]],formative=x['etymology_text'],forms=x['forms'],freeze_has_primary=True,raw_article=x['line'],raw_SHA=x['sha256'],
              formation=x['etymology_text'],positive_originals=['https://upload.wikimedia.org/wikipedia/commons/8/86/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1700whituoft%29.pdf#page=187','https://www.e-rara.ch/download/pdf/12485914.pdf#page=45'])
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
 b=B[w]
 ct=b['raw_shell_count']; adj=b['cooccurrence_upper_token_count'] if usesplits else 0
 pad=sum(v for t,v in app0 if shell in n(t))
 roles=[t for t in (shell if shell in U['targets'] else None,*split) if t]
 raw=sum(U['targets'][r]['raw_count'] for r in roles)
 approved=sum(U['targets'][r]['approved_count'] for r in roles)
 UK=up(D0(raw+approved)*10**6/1774340186) if raw else None
 excluded=set()
 if w=='provocable':
  # Registered independent alternate: provokable. Keep UK entirely unknown
  # because this separate k spelling was not covered there.
  bz=B['provokable']; ct+=bz['raw_shell_count']
  pad+=sum(v for t,v in app0 if 'provokab' in n(t))
  UK=None;roles=[]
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
  assert not named_internal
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
  if m==VERT:
   prior0,priorH=get('exact_national_recorded_rosters_d276','rank_table=? AND model=?',(rt,MODEL+'vert:en:latin-pivot:diversus'))
   d=prior0['proof']
   assert prior0['recorded_only'] and not prior0['global_certified'] and not prior0['coverage_complete'] and d['all_strict_by_analytical_scope']
   assert [list(x) for x in union]==d['full_original_roster']
   own0,_=get('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(o,136))
   for key in ('et11:membership:12483','et11:membership:12484'):assert own0['exact_scope_routing'][key]==MODEL+'vert:en:latin-pivot:diversus'
  for tier,ref,u0,u1 in union:
   if u1<floor or tier=="internal":continue
   if m==VERT:
    z=d['range_proofs'][ref];current=census(ref)
    assert z['census']==current and all(x['model']==MODEL+'vert:en:latin-pivot:diversus' for x in current['slots'])
    assert D0(z['arithmetic']['F'])<D0(str(floor))
    caps[ref]=dict(**z,reused_exact_cross_branch_bound_from=priorH)
    continue
   w=ref.partition('\t')[0]; cc=census(ref)
   if w in ALT[m]:
    target=MODEL+ALT[m][w] if ALT[m][w] else None
    if w in ALT_TYPED_SOURCE:
     assert ALT_TYPED_SOURCE[w] in cc['formation'] 
     assert w=='rejectaneous' or all(z['status']=='prior_exact_scope_hold' for z in cc['slots'])
     reason='Positive exact local formative contrast; protected scope not promoted or reassigned'
    else:
     assert all(z['status']=='documented_formation_admission_separate' and z['model']==target for z in cc['slots'])
     reason='Existing exact national formative contrast; no membership inference'
    routes[ref]=dict(census=cc,contrast_model_not_assignment=target,reason=reason)
    if w=='rejectaneous':
     routes[ref]['contrast']='Complete exact lexical adjective from Latin reiectaneus per original printed Century. No derivation through nominal rejectio. Bare archived literal independently exhausts to this one registered adjective; no canonical reroute.'
   else:
    assert w in DNUM
    caps[ref]=dict(census=cc,arithmetic=base_caps(w,srcarch[ref]))
  rr[rt]=dict(archive=arch,live=[rh,lh,oh],owner_original=ao,full_original_roster=union,exact_competitor_contrasts=routes,range_proofs=caps,
            unmapped_legacy_prior_ordinal_rows=prior,protected_exact_internal_sibling_proof=intproof,named_all_strict=all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()),all_strict_by_analytical_scope=not prior and all(D0(x['arithmetic']['F'])<D0(str(floor)) for x in caps.values()))
 out[m]=dict(scoped_incumbent=lex,floor=floor,owner_pins=[(i,h) for i,(_,h) in zip(revs,ev)],ranks=rr)
print(json.dumps(dict(schema='interal-d276-english-three-recorded-rosters/1',source_sqlite_sha256=D,source_extracts={k:H(gzip.decompress((p/(k+'.json.gz')).read_bytes()).decode()) for k in ('bnc','more-bnc','uk','dict')},models=out,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
