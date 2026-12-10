"""D260 read-only both native rank guards; no IPM or membership writes."""
from pathlib import Path
import decimal,gzip,hashlib,json,sqlite3,sys,unicodedata
src,path,approved,lookup=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def abc(p):return gzip.decompress(p.with_name(p.name+".gz").read_bytes())
def j(p):return json.loads(p.read_bytes() if p.exists() else abc(p))
D='70f018f0add13b646addf4237ac4812d6edc3105a9e1534f3961609c6975811e'
assert sha(lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt'))
pins={k:hashlib.sha256(abc(path/(k+'.json'))).hexdigest() for k in ('bnc','dict','uk')}
assert pins=={'bnc':'51a0a4cf7cbf51b998d7ad486a0b4e08326a986e7a30b9ccc0daa16d852df467','dict':'0de61f52a5fc428ab83756fed65e6a9da833e220747903e22b466c69153e8937','uk':'492b47f57aafbc5fc92dd487b5585f2d46faf99fc9ecd7a5ac9186569d11cfe9'}
b,l,u=[j(path/(k+'.json')) for k in ('bnc','dict','uk')]
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
settings={'stage643:model:vol:en:latin-pivot:benevolens':(12763,21.915817764373468,4,{
'benevolentness\tnoun':(183595,'47c0426722e721bca03cf6fb094d5c34ab1ef8b4da9992d912d07bef4b80d475','From benevolent + -ness.'),
'omnibenevolent\tadj':(280083,'6d8e8aef739a8363d83f67c27b7b0c8a5c9987eda52ae8a2a20ec8aab94ebe8f','From omni-'),
'unbenevolent\tadj':(1119208,'4d5f3369ff2769ab7b164fb731197a1eb1f9a7d61760cd6a323a00d43f835edb','From un- + benevolent.')}),
'stage643:model:anim:en:latin-pivot:unanimus':(1783,25.04952034088984,3,{
'unanimosity\tnoun':(1247234,'f3e35a4072f9706d9e0aee053d382769fa764a02158a00a0dcd8621af2263e2e','From unanimo(u)s + -ity.'),
'unanimousness\tnoun':(364793,'bc8c7eda460db3566b32c6a9a1d845ca47cba088b32d0c5d525fa16c20ffc694','From unanimous + -ness.')})}
decimal.getcontext().prec=55
d=decimal.Decimal;ceil=lambda x:x.quantize(d('0.000001'),rounding=decimal.ROUND_CEILING)
def cat(n):return min(d(100),d(100)*(1+n).ln()/d(301).ln())
def norm(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
def forms(t):
 f={norm(t),norm(t.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94')))}
 try:f.add(norm(t.encode('latin1').decode('utf8')))
 except UnicodeError:
  try:f.add(norm(t.encode('latin1').decode('cp1252')))
  except UnicodeError:pass
 return f
appsrc,_=p('ipm_source','id=?',('en/bnc-clean2.lemmatized_spacy_ipm6.json',));assert sha(approved)==appsrc['lock']['sha256']
app=[(w,d(str(v))) for z in j(approved).values() for w,v in z.items()]
uk=u['targets'];assert (u['raw_total'],u['raw_rows'],u['inferred_denominator'])==(2128165157,10938989,1774340186)
projections={}
for m,(inc,FLOOR,N,subjects) in settings.items():
 dct={};caps={}
 for ref,(n,k,edge) in subjects.items():
  w,pos=ref.split('\t');head,=[a for a in l if a['word']==w and a['pos']==pos]
  assert head['line']==n and edge in head['etymology_text']
  v,vh=p(V,'id=?',(k,));assert v['reference']==ref and len(v['slots'])==len(head['senses'])==1 and not v['supplementary_slots']
  so=v['slots'][0];sense=head['senses'][0]
  assert so['source'][1:]==[n,0,head['sha256'],sense['id']]
  assert so['status']==('prior_exact_scope_hold' if w=='omnibenevolent' else 'documented_formation_admission_separate')
  dct[ref]=dict(article_id=n,SHA=head['sha256'],sense=(sense['id'],sense['glosses']),forms=head['forms'],census=k,census_SHA=vh,prior_status=so['status'],direct_formation=edge)
  keys=[w] if w!='unanimosity' else ['unanimosity','unanimousity']
  bn0=[b[w]] if w!='unanimosity' else [b['unanimosity'],b['unanimousness']]
  assert all(any(b0['maximum_character_shell_only'] in key for b0 in bn0) for key in keys)
  if w in ('benevolentness','unanimousness','unanimosity'):
   native={key:v for z in bn0 for key,v in z['spellings'].items() if any(pat in norm(v0) for pat in keys for v0 in [key,look.get(key,key)])}
  else:native=b[w]['spellings']
  count=sum(native.values())
  co=b[w]['cooccurrence_upper_token_count'];assert co==sum(min(r[1:]) for r in b[w]['cooccurrence_bins'])>0
  badd=sum(v for key,v in app if any(pat in norm(key) for pat in keys))
  B=ceil(d(count+co)*1000000/95796123+badd)
  if w=='omnibenevolent':opts=[('omni',{'omni'}),('benevolen',{'benevolent'})]
  elif w in ('unbenevolent','benevolentness'):opts=[('benevolen',{'benevolent'})]
  elif w=='unanimousness':opts=[('unanimo',{'unanimous'})]
  else:opts=[('unanimo',{'unanimous','unanimousity','unanimosity'})]
  raw={r[0]:r for r in uk[w]['raw_exact']};adv=dict(uk[w]['approved_exact'])
  if w=='unanimosity':
   for rr in uk['unanimo']['raw_exact']:
    if any(any(key in z for key in keys) for z in forms(rr[1])):raw[rr[0]]=rr
   adv.update((k,v) for k,v in uk['unanimo']['approved_exact'] if any(key in norm(k) for key in keys))
  selected=None
  for source,aliases in opts:
   v=uk[source];rr={r[0]:r for r in v['raw_exact'] if forms(r[1])&aliases};aa={k:z for k,z in v['approved_exact'] if norm(k) in aliases}
   cost=sum(r[2] for r in rr.values())+sum(aa.values())
   if selected is None or cost<selected[0]:selected=(cost,source,sorted(aliases),rr,aa)
  if selected:raw.update(selected[-2]);adv.update(selected[-1])
  rc=sum(r[2] for r in raw.values());ac=sum(adv.values())
  assert rc>0
  U=ceil(d(rc+ac)*1000000/1774340186)
  caps[ref]=dict(BNC_IPM_upper=str(B),native_joined_BNC_counts=count,BNC_grouped_split_positive=co,BNC_approved_padding=str(badd),UK_IPM_upper=str(U),UK_padded_counts=ac,UK_native_counts=rc,
                 UK_optional_split_support=selected[1:3] if selected else None,notes='Original conservative orthographic family envelope, no source point or new absence-based zero.')
 ranks={}
 for rank in ('stage643_model_rank','stage643_working_rank'):
  r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
  dc,*elsewhere=r['documented_candidates'];assert dc['F']==[FLOOR,FLOOR] and dc['typed_frequency'] and live['representative_F_lower']==FLOOR
  assert all(v['F'][1]<FLOOR for v in elsewhere) and r['documented_representative']==f'et11:lexeme:{inc}'
  assert live['status']=='recorded_competitor_not_strictly_bounded' and not live['coverage_complete'] and not live['global_certified']
  assert not r['open_prior_competitors'] and not r['open_internal_competitors']
  ar={};rows=live['recorded_competitors'];old_b=None
  assert len(rows)==N and set(x[0] for x in rows)=={'external'} and set(x[1] for x in rows if x[3]>=FLOOR)==set(subjects)
  for tab in A:
   z,zh=p(tab,'rank_table=? AND model=?',(rank,m));ar[tab]=zh
   assert [x[:3] for x in z['recorded_competitors']]==[x[:3] for x in rows]
   if old_b is None:old_b={v['candidate']:v['nonpoint_sources'] for v in z['external_blocker_source_intervals']}
  nout={}
  for ref,nx in caps.items():
   h=old_b[ref];sv=[d(str(v[1])) for k,v in h.items() if 'hermit_' in k];assert len(sv)==2
   S=sum(sv)/2
   F=ceil((cat(d(nx['BNC_IPM_upper']))+cat(S)+cat(d(nx['UK_IPM_upper'])))/3)
   nout[ref]=dict(**nx,F_upper=str(F),archived_subtitle_bounds={k:v for k,v in h.items() if 'hermit_' in k},strict=F<d(str(FLOOR)))
  ranks[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,all_original_edges=rows,archive_SHAs=ar,candidate_bounds=nout)
 projections[m]=dict(projections=ranks,F_floor=FLOOR,incumbent=f'et11:lexeme:{inc}',exact_frozen_roster=dct,all_strict=all(a['strict'] for r in ranks.values() for a in r['candidate_bounds'].values()))
print(json.dumps(dict(schema='interal-d260-two-en-original-roster-bound-replay/1',reference_SQLite=D,receipt_SHAs=pins,models=projections,archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
