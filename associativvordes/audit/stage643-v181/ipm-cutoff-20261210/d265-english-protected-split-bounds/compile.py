"""Conservative source envelopes only: exhaustive single split locations and archived scopes."""
import gzip,hashlib,json,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
P=Path(__file__).parent/'evidence'; C,BA=map(Path,sys.argv[1:])
c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(n):return json.loads(gzip.decompress((P/(n+'.json.gz')).read_bytes()))
def H(x):return hashlib.sha256(x).hexdigest()
def get(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),[t,w,list(args),H(x.encode())]
def N(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
bp,uk0,f0,lex=map(J,('bnc-split','uk-split','positive-fallback','lexical'))
assert bp['rows']==f0['rows']==13183627 and (uk0['rows'],uk0['mass'])==(10938989,2128165157)
lock={B:'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',W:'4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'}
assert dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))==lock and H(BA.read_bytes())==lock[B]
bv=[(w,D(str(v))) for z in json.loads(BA.read_bytes()).values() for w,v in z.items()]
def ipm(n,d):return D(n)*1000000/d
def up(y):return y.quantize(D('.000001'),rounding=ROUND_CEILING)
def f(x):return min(D(100),D(100)*(1+x).ln()/D(301).ln())
registry={
'hered:en:latin-pivot:hereditas':('5294',24.76154585417401,{
 'hereditarian\tadj':(90966,('hereditarian','hereditarians'),'hold'),
 'hereditarian\tnoun':(90965,('hereditarian','hereditarians'),'hold'),
 'hereditariness\tnoun':(224434,('hereditariness',),'active'),
 'nonhereditary\tadj':(224109,('nonhereditary',),'hold')}),
'fac:en:latin-pivot:purifico':('1207',17.53518276090064,{
 'copurification\tnoun':(320259,('copurification','copurifications'),'active'),
 'immunopurification\tnoun':(310977,('immunopurification','immunopurifications'),'active')}),
'nutr:en:latin-pivot:nutritus':('8355',16.281420181486077,{
 'innutritious\tadj':(131785,('innutritious',),'active'),
 'nutritiously\tadv':(165178,('nutritiously',),'active'),
 'nutritiousness\tnoun':(165179,('nutritiousness',),'hold')})}
def proof_br(variants,fallback):
 BR,WR,WA={},{},{};spb=spw=0;by={}
 for term in variants:
  x,y=bp['targets'][term],uk0['targets'][term]
  cc=[[term[:j],term[j:]] for j in range(1,len(term))]
  assert [z[:2] for z in x['joins']]==[z[:2] for z in y['joins']]==cc
  for a,b,n,bins in x['joins']:assert n==sum(min(q[1:]) for q in bins)
  for k,v in x['joined'].items():assert BR.get(k,v)==v;BR[k]=v
  for z in y['joined_raw']:assert WR.get(z[0],z)==z;WR[z[0]]=z
  for z in y['joined_approved']:assert WA.get(z[0],z)==z;WA[z[0]]=z
  n=sum(q[2] for q in x['joins']);m=sum(min(n+an,o+ao) for _,_,n,o,an,ao in y['joins'])
  spb+=n;spw+=m;by[term]=[n,m]
 if fallback:
  assert variants==('hereditariness',) and not sum(BR.values()) and not spb
  BR=f0['targets']['hereditar']['joined']; assert sum(BR.values())>0;search=('hereditar',)
 else:search=variants
 BRN=sum(BR.values());WRN=sum(z[2] for z in WR.values());WAN=sum(z[2] for z in WA.values())
 assert BRN+spb>0 and WRN+WAN+spw>0
 boundB=up(ipm(BRN+spb,95796123)+sum(v for k,v in bv if any(x in N(k) for x in search)))
 boundW=up(ipm(WRN+WAN+spw,1774340186))
 return boundB,boundW,dict(BNC_native_and_splits=[BRN,spb],UK_native_approved_and_splits=[WRN,WAN,spw],all_single_splits_exhaustively_charged=True,individual_form_upper_counts=by,broad_positive_BNC_lexical_shell_only=bool(fallback))
rows=[];Q='stage643_current_recorded_pool';V='stage643_v181_reconciled_census'
for tail,(w0,floor,subjects) in registry.items():
 model='stage643:model:'+tail;fam='et11:family:'+tail.split(':')[0]; win='et11:lexeme:'+w0
 C0={};locks=[]
 for ref,(line,variants,expected) in subjects.items():
  word,pos=ref.split('\t'); native,=[z for z in lex if z['word']==word and z['pos']==pos]
  assert native['line']==line and len(native['senses'])==1
  assert all((N(x['form']) in variants or x['form'].split() in (['more',word],['most',word])) for x in native['forms'] or [])
  cs,cl=get(V,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",(fam,ref)); locks.append(cl)
  s,=cs['slots'];n,=native['senses'];assert cs['source_articles']==1 and not cs['supplementary_slots']
  assert s['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',line,0,native['sha256'],n['id']] and s['glosses']==n['glosses']
  hs0=s.get('v156_exact_prior_holds',[])+s.get('holds',[])
  if expected=='hold':
   assert s['status']=='prior_exact_scope_hold' and cs['v181_whole_typed_model'] is None
  else:
   assert s['status']=='documented_formation_admission_separate' and cs['v181_whole_typed_model']==model and not hs0
  for q in hs0:
   record,hl=get(q['table'],'model=? AND reference=? AND reading=?',(q['model'],ref,q['key']))
   assert q['sha256']==hl[-1];locks.append(hl)
  bc,uc,metadata=proof_br(variants,word=='hereditariness')
  C0[ref]=(bc,uc,dict(**metadata,scope_preserved=s['status'],old_exact_hold_SHA=[v['sha256'] for v in hs0],native_scope=s['source']))
 for rank in ('stage643_model_rank','stage643_working_rank'):
  r,rp=get(rank,'model=?',(model,));q,qp=get(Q,'rank_table=? AND model=?',(rank,model))
  assert q['status']==r['current_recorded_pool_status']=='recorded_competitor_not_strictly_bounded' and not r['new_or_changed_model_competitor_coverage_requires_recheck'] and not (r['open_internal_competitors'] or r['open_prior_competitors'])
  candidate,=[w for w in r['documented_candidates'] if w['lexeme']==win]
  assert q['documented_representative']==win and q['representative_F_lower']==candidate['F'][0]==floor and candidate['typed_frequency']
  original={};al=[]
  for tab in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   a,ap=get('stage643_'+tab+'_disposition','rank_table=? AND model=?',(rank,model));al.append(ap)
   assert a['recorded_competitors']==q['recorded_competitors']
   if tab=='original_cap_model':original={z['candidate']:z['nonpoint_sources'] for z in a['external_blocker_source_intervals']}
  assert {z[1] for z in q['unbounded_or_overlapping_recorded_competitors']}==set(C0)
  new={}
  for k,(b,w,docs) in C0.items():
   r0=original[k];subs=[v[1] for s,v in r0.items() if 'hermit_' in s]
   assert r0[B]==r0[W]==[0,None] and len(subs)==2 and all(v is not None for v in subs)
   sc=float(up((f(b)+f(w)+f(sum(D(str(v)) for v in subs)/2))/3));assert sc<floor,(model,k,sc)
   new[k]=dict(**docs,upper_F=sc,upper_BNC=str(b),upper_UKWaC=str(w),preserved_old_IPM=r0)
  ee=[z[:3]+[new[z[1]]['upper_F']] if z[1] in new else z for z in q['recorded_competitors']]
  mx=max([z[-1] for z in ee]+[v['F'][1] for v in r['documented_candidates'] if v['lexeme']!=win])
  assert mx<floor,(model,mx)
  rows.append(dict(rank_table=rank,model=model,winner=win,F=candidate['F'],live_rank_sha256=rp[-1],live_q_sha256=qp[-1],live_edges=q['recorded_competitors'],held_edges=q['unbounded_or_overlapping_recorded_competitors'],new_edges=ee,maximum_possible_F=mx,archive_locks=[*al,*locks],recorded_only=True,coverage_complete=False,global_certified=False,proof={'comparisons':new,'source_points_written':False}))
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
