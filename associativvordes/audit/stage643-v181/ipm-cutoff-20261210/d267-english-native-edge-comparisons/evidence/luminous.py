"""Read-only recorded-roster comparison using D266 and native whole-source envelopes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,BA,Sub,UD=map(Path,sys.argv[1:]);c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def get(t,x,a):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',a);return json.loads(s),H(s.encode())
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
s16='en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json';s18='en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
Bh='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';Wh='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
a16='e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d';a18='f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50'
assert H(BA.read_bytes())==Bh and dict(c.execute('select id,sha256 from ipm_source where id in (?,?,?,?)',(B,W,s16,s18)))=={B:Bh,W:Wh,s16:a16,s18:a18}
b,w,h,wb=map(J,(Bp,Wp,Sub,UD));pt=wb['targets']['luminous']
assert b['rows']==13183627 and wb['rows']==w['rows']==10938989 and wb['mass']==w['mass']==2128165157
k,=[z for z in pt['joined_approved'] if z[1]=='luminous'];assert k==['14805','luminous',4315,2.43189]
def narrow(w):return w.strip().casefold().strip(".\"'")
exact_web=[x for x in pt['joined_raw'] if narrow(x[1])=='luminous']
assert {(x[1],x[2]) for x in exact_web}=={('luminous',4065),('Luminous',225),('LUMINOUS',16),('luminous.',8),('...luminous',1)} and sum(x[2] for x in exact_web)==4315
for y,q in [('2016',528),('2018',661)]:
 z=h[y]
 assert z['approved_sha']=={'2016':a16,'2018':a18}[y]
 src,=z['luminous_exact_raw']; app,=z['luminous_exact_approved']
 assert src[1:3]==app[1:3]==['luminous',q] and z['integer_agreement']>z['approved_rows']*.99
assert h['2016']['raw_sha']=='188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800' and h['2018']['raw_sha']=='7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506'
opts=[
 ('luminously','adv',108615,1,None),
 ('non-luminous','adj',234422,1,'https://files.eric.ed.gov/fulltext/ED622330.pdf#page=242'),
 ('radio-luminous','adj',266466,1,'https://academic.oup.com/mnras/article/519/4/4902/6895559'),
 ('self-luminous','adj',1028639,5,'https://files.eric.ed.gov/fulltext/ED622330.pdf#page=242')
]
m='stage643:model:lumin:en:latin-pivot:luminosus';fam='et11:family:lumin'; floor=19.39518139935692
lex={x['line']:x for x in J(L)}; ba=[(key,x) for row in J(BA).values() for key,x in row.items()]
assert lex[339125]['word']=='nonluminous' and lex[339125]['etymology_text']==lex[234422]['etymology_text']=='From non- + luminous.'
old=[['external','luminously\tadv',34.08625804014301,34.08625804014301]]+[['external',x[0]+'\tadj',100,100] for x in opts[1:]]
rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));r,rh=get(t,'model=?',(m,))
 assert p['status']=='recorded_competitor_not_strictly_bounded' and p['recorded_competitors']==old and not p['coverage_complete'] and not p['global_certified'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
 assert p['representative_F_lower']==floor and p['documented_representative']=='et11:lexeme:6712'
 cand={x['lexeme']:x for x in r['documented_candidates']}; rep=cand['et11:lexeme:6712']; assert rep['F']==[floor,floor] and rep['word']=='luminous' and rep['typed_frequency']
 assert cand['et11:lexeme:6718']['F'][1]==8.315975177698306
 arch={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'
  a,ah=get(tab,'rank_table=? AND model=?',(t,m));assert a['recorded_competitors']==old;arch[tab]=ah
  if k=='original_cap_model':se={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
 summary={}
 for word,pos,idx,count,src in opts:
  ref=word+'\t'+pos; v=lex[idx]; key=word.replace('-','')
  assert v['word']==word and v['pos']==pos and len(v['senses'])==count
  ce,ch=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",(fam,ref)); assert ce['source_articles']==1 and not ce['supplementary_slots'] and len(ce['slots'])==count
  z,zh=get('stage643_v158_alternate_source_census','id=?',(ce['v158_alternate_source_census_key'],));holds=[]
  for n,(s,s2) in enumerate(zip(ce['slots'],v['senses'])):
   assert s['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',idx,n,v['sha_without_newline'],s2['id']] and s['glosses']==s2['glosses']
   for rr in (s.get('v156_exact_prior_holds',[])+s.get('holds',[])):
    l,lh=get(rr['table'],'model=? AND reference=? AND reading=?',(m,ref,rr['key']));assert lh==rr['sha256'];holds.append(lh)
  if word=='radio-luminous':assert ce['v181_whole_typed_model'] is None and len(holds)==1 and ce['slots'][0]['status']=='prior_exact_scope_hold'
  else:assert ce['v181_whole_typed_model']==m and all(q['status']=='documented_formation_admission_separate' for q in ce['slots'])
  i,j=b['targets'][key],w['targets'][key]; prev=se[ref]
  assert [zz[:2] for zz in i['joins']]==[zz[:2] for zz in j['joins']]==[[key[:n],key[n:]] for n in range(1,len(key))]
  for _,_,u,zz in i['joins']:assert u==sum(min(x,y) for _,x,y in zz)
  Bn=sum(i['joined'].values())+sum(x[2] for x in i['joins']); bap=sum(v for word0,v in ba if key in word0.casefold())
  Bcap=up(Bn,95796123)+bap
  # Precisely remove duplicate display mass from the aligned UK luminous spelling bucket.
  # All other cuts retain the journal's deliberately summed upper on both constituents.
  wj=[]; Wn=sum(x[2] for x in j['joined_raw'])+sum(x[2] for x in j['joined_approved'])
  for a,b0,g,k,e,f in j['joins']:
   raw=min(g+e,k+f)
   if b0=='luminous':
    assert k==4345 and f==4315 and g+e>=k
    raw=k
   wj.append([a,b0,raw]);Wn+=raw
  Wcap=up(Wn,1774340186)
  sx=[]; sub_counts={}
  if word=='luminously':
   assert prev[s16]==[0,.00187] and prev[s18]==[0,.001447];sx=[.00187,.001447]
  else:
   assert prev[B]==prev[W]==prev[s16]==prev[s18]==[0,None]
   for y,source in [('2016',s16),('2018',s18)]:
    z=h[y];q=z['targets'][key]
    assert q['physical_upper']==sum(x[2] for x in q['joined_raw'])+sum(x[2] for x in q['joined_approved'])+sum(min(g+e,k+f) for a,b0,g,k,e,f in q['splits'])
    zz,=[x for x in q['splits'] if x[1]=='luminous']; assert zz[3]==zz[5] and zz[3]=={'2016':528,'2018':661}[y] and min(zz[2]+zz[4],zz[3]+zz[5])==zz[3]+zz[5]
    native=q['physical_upper']-zz[5]; assert native>0
    sx.append(up(native,z['denominator'])); sub_counts[source]=native
  assert Bcap>0 and Wcap>0 and all(x>0 for x in sx)
  mx=(math.log1p(Bcap)+math.log1p(Wcap)+math.log1p(sum(sx)/2))*100/(3*math.log(301)); assert mx<floor
  summary[ref]=dict(edge=next(x for x in old if x[1]==ref),new_F_max=mx,census_sha=ch,alternate_census_sha=zh,holds_preserved=holds,prior=prev,
   scopes=[x['source'] for x in ce['slots']],source_native_upper={B:[0,Bcap],W:[0,Wcap],s16:[0,sx[0]],s18:[0,sx[1]]},source_native_token_counts={B:Bn,W:Wn,**sub_counts},
   web_all_form_splits=wj,broader_approved_BNC_bucket_IPM=bap,attestation=src)
 rows.append(dict(model=m,rank_table=t,winner=rep['lexeme'],F=rep['F'],F_lower=floor,live_q_sha256=ph,live_rank_sha256=rh,archived=arch,full_roster=old,
  scope_proofs=summary,maximum_possible_F=max(8.315975177698306,*(x['new_F_max'] for x in summary.values())),documented_sibling_max=8.315975177698306,coverage_complete=False,global_certified=False,recorded_only=True))
print(json.dumps(dict(rows=rows,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,BA,Sub,UD)},native_uk_luminous_positive_disjoint_raw_preimages=exact_web,
 native_subtitle_luminous_exact=[dict(year=y,raw=q['luminous_exact_raw'],approved=q['luminous_exact_approved']) for y,q in h.items()],no_lexical_IPM_mutation=True,no_db_writes=True),sort_keys=True,ensure_ascii=False,indent=2))
