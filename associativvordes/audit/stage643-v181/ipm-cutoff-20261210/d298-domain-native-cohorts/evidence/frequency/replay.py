import sqlite3,json,hashlib,sys,re,unicodedata,decimal,math
from pathlib import Path
src,app=map(Path,sys.argv[1:]);local=Path(__file__).parent
pv,dn,bn=(local/k for k in ('source.json','den-all.json','bnc.json'))
sys.path.insert(0,str(local.parents[2]))
from apply_bounds import recalc
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
DB='immutable_parent_with_locked_sources_and_active_rosters'
dd=json.loads(dn.read_bytes())
den=1774340186
assert dd['candidates']==[den] and dd['all_exact_integer_roundtrip']=={str(den):133124} and dd['file_rows']==133124 and dd['all_integer_denominators_bounded_by_original_mass']==2128165157
j=json.loads(pv.read_bytes())
assert [j[k] for k in ('archive_SHA','approved_SHA','body_SHA','raw_total','raw_rows','inferred_denominator','approved_rows')]==['d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4','4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b','fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',2128165157,10938989,den,133124]
bb=json.loads(bn.read_bytes())
assert [bb[k] for k in ('raw_SHA','lookup_SHA','raw_rows','denominator')]==['c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040','8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',13183627,95796123]
assert sha(app)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
ba={k:v for row in json.loads(app.read_bytes()).values() for k,v in row.items()}
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
M='stage643:model:st:en:latin-pivot:stabilis'
floor=80.36315723613616
NS='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
cfg={w:(v,s) for w,v,s in c.execute("select id,category,sha256 from ipm_source where language='en' and available=1")}
assert cfg[NS]==('web',j['approved_SHA']) and sorted(v for v,s in cfg.values())==['normative','subtitles','subtitles','web']
def norm(s):return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if 'a'<=ch<='z')
B={}
for k,t in j['targets'].items():
 xx=t['raw_exact']; yy=t['approved_exact']; assert t['raw_count']==sum(x[2] for x in xx) and t['approved_count']==sum(x[1] for x in yy)
 assert len({x[0] for x in xx})==len(xx) and len({x[0] for x in yy})==len(yy)
 assert all(len(x[3])==64 and 0<x[0]<=10938989 and x[2]>0 for x in xx) and all(x[1]>0 for x in yy)
 for x in xx:
  s=x[1]; raw=s.encode('latin1')
  ss={s, s.translate(str.maketrans('', '', '\x80\x91\x92\x93\x94'))}
  for enc in ('utf8','cp1252'):
   try:ss.add(raw.decode(enc));break
   except UnicodeDecodeError:pass
  assert any(re.search(t['filter'],norm(f)) for f in ss),(k,s)
 assert all(re.search(t['filter'],norm(x[0])) for x in yy)
 B[k]=t['raw_count']+t['approved_count']
spec={
'bistability':('bi','stability','noun','28dd2f7948471e5d9fe6f2a260ee9b1a7cb026fe50ade6a2dab2e42049e54ef7',306097),
'metastability':('meta','stability','noun','29eaefbe21b38eb5ffad721ae1982644f42b189ee19d856d7f322f9077245d0c',93498),
'photostabilize':('photo','stabilize','verb','af50ed80fcf9082e5f41cc46046c3d3f6f71d9f792f75778d803fd7afed94a97',135776)}
out={}
for w,(left,right,pos,cid,line) in spec.items():
 ref=w+'\t'+pos
 z,zh=p('stage643_v181_reconciled_census','id=?',(cid,)); r,=z['slots']
 assert z['reference']==ref and r['source'][1:3]==[line,0] and not z['supplementary_slots']
 count=B[w]+min(B[left],B[right])
 assert count>0 and B[w]>0
 IP=float((decimal.Decimal(count)*1000000/decimal.Decimal(den)).quantize(decimal.Decimal('.000001'),rounding=decimal.ROUND_CEILING))
 wf=min(100,100*math.log1p(IP)/math.log(301));F=(100+100+wf)/3
 bproof=None
 if F>=floor:
  b=bb['targets'][w]; assert b['split_constituents']==[left,right]
  assert b['cooccurrence_upper_token_count']==sum(min(q[1:]) for q in b['cooccurrence_bins'])
  assert b['raw_shell_count']==sum(b['spellings'].values())
  approved_join=sum(v for k,v in ba.items() if b['maximum_character_shell_only'] in norm(k))
  lpat='^'+left+'$'
  rpat=(r'^stabilit(?:y|ies)$' if right=='stability' else r'^stabili[sz](?:e|es|ed|ing)$')
  approved_split=min(sum(v for k,v in ba.items() if re.search(lpat,norm(k))),sum(v for k,v in ba.items() if re.search(rpat,norm(k))))
  N=b['raw_shell_count']+b['cooccurrence_upper_token_count']
  BIP=float((decimal.Decimal(N)*1000000/decimal.Decimal(bb['denominator'])+decimal.Decimal(str(approved_join+approved_split))).quantize(decimal.Decimal('.000001'),rounding=decimal.ROUND_CEILING))
  assert BIP>0
  bF=min(100,100*math.log1p(BIP)/math.log(301));F=(100+bF+wf)/3
  bproof=dict(raw_joined=b['raw_shell_count'],raw_split_intersection=b['cooccurrence_upper_token_count'],approved_join=approved_join,approved_split=approved_split,upper_IPM=BIP)
 env={source:[0,IP] if source==NS else ([0,bproof['upper_IPM']] if category=='normative' and bproof else [0,None]) for source,(category,_) in cfg.items()}
 method_F,cat=recalc({source:{'category':category} for source,(category,_) in cfg.items()},env)
 assert abs(F-method_F[1])<1e-12 and method_F[1]<floor, (w,F,method_F,bproof)
 F=method_F[1]
 hits={}
 for rank in ('stage643_model_rank','stage643_working_rank'):
  xx,h=p('stage643_current_recorded_pool','rank_table=? AND model=?',(rank,M))
  ed,=[e for e in xx['recorded_competitors'] if e[1]==ref]
  assert ed[0]=='external' and ed[2]==100 and xx['representative_F_lower']==floor and not xx['global_certified'] and xx['strict_recorded_representative']=='et11:lexeme:11141'
  hist={}
  for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   a,ah=p('stage643_'+k+'_disposition','rank_table=? AND model=?',(rank,M))
   b,=[b for b in a['recorded_competitors'] if b[1]==ref];assert b[0]=='external' and b[2]==100
   hist[k]=[ah,b]
  hits[rank]=dict(pool_SHA=h,raw_typed_edge=ed,old_layers=hist)
 out[w]=dict(census=cid,census_SHA=zh,source_reading=r['source'],source_gloss=r['glosses'],typed_rank_historical_scopes=hits,
  raw_joined_and_padded_approved_count=B[w],separate_support_counts=[B[left],B[right]],separate_alignment_upper_count=min(B[left],B[right]),total_upper_count=count,
  recorded_web_IPM_upper=IP,recorded_normative_BNC_proof=bproof,recorded_F_upper=F,representative_F_lower=floor,strict_margin=floor-F,
  native_unquoted_inflections='The joined substring includes ordinary inflections and case/hyphen punctuation; photostabilise and photostabilize both included, padded broader joined stems including related derivatives. Standalone split via min of fully observed literal possible parts, not asserted adjacency.',
  no_global_certification=True,normalization_no_unknown_alias_claim=True,point=None)
print(json.dumps(dict(schema='interal-d296-three-en-stabilis-web-shot/1',source_SHA=sha(pv),BNC_source_SHA=sha(bn),BNC_approved_SHA=sha(app),database_SHA=DB,denominator_receipt_SHA=sha(dn),cases=out,no_lexeme_frequency_writes=True),ensure_ascii=False,sort_keys=True,indent=2))
