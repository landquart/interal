"""Immutable national EN archive and positive source count replay. No DB writes."""
import gzip,sqlite3,json,hashlib,sys,unicodedata,decimal
from pathlib import Path
src,p,app=map(Path,sys.argv[1:])
def sha(x):
 with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='279ab0b70584858f82c63892cd286488909152e6ddf4304197f438088e9a3e2a'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,where,args):
 x,=c.execute('select payload from stage643_'+t+' where '+where,args).fetchone()
 return json.loads(x),H(x)
def read(k):return json.loads(gzip.decompress((p/(k+'.json.gz')).read_bytes()))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B=read('bnc'); L=read('dict'); U=read('uk'); S=read('hermit')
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
K={'self-contain':('verb','fe95a76f511c0dc2b57dc27cca7f00ab3fa031fd48e2de05d97a423bf063bf99','selfcontain',{'contain','contains','contained','containing'},None),
'quasi-independent':('adj','ceaabff563070ed379f0c040183a4b93edbdee1ccc0228108df20be6ec4c76a3','quasiindependen',{'quasi'},'quasi'),
'subinspector':('noun','b531ce81bab3a431f104d58ff0aab04d8f4cba2d40020f9fa40cf6de0e05c19e','subinspect',{'sub'},'sub'),
'detective inspector':('noun','fb5978c7d8bc29c04f58294da14708fc0008583eea8a32f3bf076734974bcbbf','detectiveinspect',{'detective','detectives'},'detective')}
TEN='stage643:model:ten:en:prefix:together:con'; PEND='stage643:model:pend:en:prefix:away:de'; INS='stage643:model:spec:en:latin-pivot:inspector'; SPEC='stage643:model:spec:en:prefix:direction:in'
models={TEN:(TEN,[128],11751,83.26613932432944,['self-contain']),PEND:(PEND,[130],8807,79.54678778206242,['quasi-independent']),INS:(SPEC,[126,141],10976,64.82154118946292,['subinspector','detective inspector'])}
def base_caps(w,old_sub):
 pos,key,shell,herpart,ukpart=K[w]
 b=B[w];counts=b['raw_shell_count']+b['cooccurrence_upper_token_count']
 pad=sum(v for t,v in app0 if shell in n(t))
 assert b['cooccurrence_upper_token_count']>0
 BNC=up(D0(counts)*10**6/95796123+pad)
 U0=U['targets'][w]
 Uparts=U['targets'][ukpart] if ukpart else None
 Uraw=U0['raw_count']+(Uparts['raw_count'] if Uparts else 0)
 Upad=U0['approved_count']+(Uparts['approved_count'] if Uparts else 0)
 UK=None if not Uparts else up(D0(Uraw+Upad)*10**6/1774340186)
 Sv=[];wh={}
 if w in ('self-contain','detective inspector','quasi-independent'):
  for y,x in sorted(S.items()):
   def incl(v):return shell in n(v) or n(v) in herpart
   actual=[(i,r,t,h) for i,r,t,h in x['native_reread_rows'] if incl(r)]
   aa=[(i,r,t) for i,r,t in x['approved_hits'] if incl(r)]
   count=sum(t for i,r,t,h in actual)
   assert count>0
   val=up(D0(count)*10**6/x['normative_denominator']+sum(D0(t) for i,r,t in aa))
   Sv.append(val);wh[y]=dict(native_envelope_count=count,approved_orthographic_pad=str(sum(D0(t) for _,_,t in aa)),source_upper=str(val),raw=x['raw_sha256'],approved=x['approved_sha256'])
 else:
  assert old_sub and len(old_sub)==2
  Sv=[D0(str(x[1])) for x in old_sub.values()]
 chosen=None
 if w in ('quasi-independent','subinspector'):
  chosen=[BNC,None, None if w=='quasi-independent' else sum(Sv)/2]
 elif w=='self-contain':
  chosen=[BNC,None,sum(Sv)/2]
 elif w=='detective inspector':
  chosen=[BNC,UK,sum(Sv)/2]
 F=up(sum(100 if v is None else cat(v) for v in chosen)/3)
 return dict(F=str(F),BNC=dict(joined_original=b['raw_shell_count'],split_document_length_bin_max=b['cooccurrence_upper_token_count'],approved_padding_IPM=str(pad),cap=str(BNC)),
             UK=dict(numerator_original=Uraw,numerator_supplement=Upad,cap=str(UK) if UK is not None else None),HeRMIT=wh or old_sub,categories=[None if x is None else str(x) for x in chosen])
def census(w):
 pos,key,shell,her,uk=K[w];ref=w+'\t'+pos
 v,h=get(V,'id=?',(key,));assert v['reference']==ref and not v['supplementary_slots']
 x,=[d for d in L if d['word']==w and d['pos']==pos]
 for i,(z,raw) in enumerate(zip(v['slots'],x['senses'],strict=True)):
  assert z['source'][1:]==[x['line'],i,x['sha256'],raw['id']]
  for f in z.get('holds',[]):
   rr,hh=get(f['table'].removeprefix('stage643_'),'model=? AND reference=? AND reading=?',(f['model'],ref,f['key']))
   assert hh==f['sha256'] and not rr['membership_admitted']
 return dict(census_id=key,SHA=h,word=w,senses=[(i,z['id'],z.get('glosses')) for i,z in enumerate(x['senses'])],formative=x['etymology_text'],forms=x['forms'],slots=v['slots'])
out={}
for m,(o,revs,lex,floor,focus) in models.items():
 ev=[get('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(o,i)) for i in revs]
 owner=ev[-1][0]; assert owner['authority']=='user_direct_correction'
 assert owner['exact_scope_routing'][f'et11:membership:{lex}']==m
 keys=tuple(f'{w}\t{K[w][0]}' for w in focus)
 dlo={}
 for rt in R:
  archs={};orig=[]
  for e,eh in ev:
   a,b=e['original_rank'][rt];orig.append((H(a),H(b),json.loads(b)['recorded_competitors']))
  ref=orig[-1][2]
  assert all(t[2]==ref for t in orig)
  archdata={}
  for at in A:
   dr,dh=get(at+'_disposition','rank_table=? AND model=?',(rt,o));archs[at]=dh
   assert dr['recorded_competitors']==ref,(at,m)
   archdata[at]=dr
  r,rh=get(rt.removeprefix('stage643_'),'model=?',(m,));live,lh=get(Q,'rank_table=? AND model=?',(rt,m));original,oh=get(Q,'rank_table=? AND model=?',(rt,o))
  assert r['documented_representative']==f'et11:lexeme:{lex}' and live['representative_F_lower']==floor
  assert live['status']=='coverage_recheck_required' and not live['coverage_complete'] and not live['global_certified']
  assert all(x['F'][1]<floor for x in r['documented_candidates'] if x['lexeme']!=r['documented_representative'])
  assert not r['open_prior_competitors'] and not r['open_internal_competitors']
  assert set((t[0],t[1],t[3]) for t in live['recorded_competitors'])<=set((t[0],t[1],t[3]) for t in ref)
  if m==INS:
   assert {x[1] for x in live['recorded_competitors']}=={'subinspector\tnoun'} 
   alt={'inspectability\tnoun':('0913e370250c7921610fa0213353d5e0e1182eed3b618e8d9ada20271eed4789',SPEC),'inspectable\tadj':('0899ff4d524eb359e13b712d7561fc6a81f8721dec43a1329e53b7c9e02d5591',SPEC),'reinspect\tverb':('2f7e355f6d8ca105520777f62889c753efdde83ea9e7121af23a8392cdd48e1e',SPEC),'reinspection\tnoun':('5b0b021d7c26413404086a1aefca755ecf225044ddcf609cac839a541be46a20','stage643:model:spec:en:latin-pivot:inspectio')}
  else:alt={}
  assert {x[1] for x in ref if x[3]>=floor}==set(keys)|set(alt)
  ans={};cc={}
  for w,k in zip(focus,keys):
   cc[k]=census(w)
   old_sub={}
   for t in archdata['original_cap_model'].get('external_blocker_source_intervals',[]):
    if t['candidate']==k:old_sub={j:v for j,v in t['nonpoint_sources'].items() if 'hermit_' in j}
   ans[k]=base_caps(w,old_sub)
  ra={}
  for k,(i,dest) in alt.items():
   vv,hh=get(V,'id=?',(i,));assert vv['reference']==k and not vv['supplementary_slots'] and len(vv['slots'])==1
   s,=vv['slots'];assert s['status']=='documented_formation_admission_separate' and s['model']==dest
   ra[k]=dict(census=i,record_SHA=hh,destination=dest,slot=s)
  dlo[rt]={'owner_original':orig,'archive_SHA':archs,'current_SHA':[rh,lh,oh],'all_live':live['recorded_competitors'],'incipient_alternate_routes':ra}
  ok=all(D0(x['F'])<D0(str(floor)) for x in ans.values())
 out[m]=dict(representative=lex,floor=floor,archived_ranks=dlo,owner_events=[(i,h) for i,(_,h) in zip(revs,ev)],exact_source_scopes=cc,comparison_caps=ans,strict_all_recorded=ok)
print(json.dumps(dict(schema='interal-d270-national-english-three-positive-rosters/1',source_sqlite_sha256=D,source_extracts={k:H(gzip.decompress((p/(k+'.json.gz')).read_bytes()).decode()) for k in ('bnc','uk','dict','hermit')},models=out,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
