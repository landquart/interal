"""Both exact artifex projections with conservative original-source split ceilings."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
P=Path(__file__).parent/'evidence'
C,B,U=map(Path,sys.argv[1:])
db=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(n):return json.loads(gzip.decompress((P/(n+'.json.gz')).read_bytes()))
def h(b):return hashlib.sha256(b).hexdigest()
def get(t,w,args):
 x,=db.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),[t,w,list(args),h(x.encode())]
def norm(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
B0,U0=B.read_bytes(),U.read_bytes()
bn='en/bnc-clean2.lemmatized_spacy_ipm6.json';uk='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
assert h(B0)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f' and h(U0)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
for name,body in ((bn,B0),(uk,U0)):assert db.execute('select sha256 from ipm_source where id=?',(name,)).fetchone()==(h(body),)
b={w:D(str(v)) for z in json.loads(B0).values() for w,v in z.items()}
u={w:D(str(v)) for z in json.loads(U0).values() for w,v in z.items()}
bp=J('bnc-pool');be=J('bnc-exact');UW=J('uk-pool');ww=UW['targets'];ss=J('hermit-full');ex=J('full-replay-hermit');lex=J('native')
assert (UW['raw_rows'],UW['raw_total'],UW['inferred_denominator'],UW['approved_rows'])==(10938989,2128165157,1774340186,133124)
def up(x):return D(x).quantize(D('.000001'),rounding=ROUND_CEILING)
def ipm(n,den):return D(n)*1000000/den
def near(n,den):return ipm(n,den).quantize(D('.000001'),rounding=ROUND_HALF_UP)
def f(x):return min(D(100),D(100)*(1+x).ln()/D(301).ln())
def cap(v):return float(up(sum(f(x) for x in v)/3))
def sub(year):
 x=ss[year];d=x['normative_denominator'];full=ex[year];nfkc=full['candidates'][2]
 assert db.execute('select sha256 from ipm_source where id=?',(x['source'],)).fetchone()==(x['approved_sha256'],) and full['display']==x['approved_sha256']
 assert (full['original'],full['rows'])==(x['raw_sha256'],x['full_rows'])
 assert (nfkc['hits'],nfkc['errors'],nfkc['valid_tokens'])=={'2016':(868069,377,534751689),'2018':(990478,471,690871578)}[year]
 assert nfkc['hits']+nfkc['errors']=={'2016':868446,'2018':990949}[year]
 A={k:D(v) for _,k,v in x['approved_hits']};R={k:v for _,k,v,_ in x['native_reread_rows']}; assert set(A)=={'artificial','artificials'}
 for k in A:
  contributing=[(w,n) for v,w,n in nfkc['witnesses'] if v==k]
  assert all(R[w]==n and unicodedata.normalize('NFKC',w.casefold())==k for w,n in contributing)
  assert len(contributing)==(2 if year=='2018' and k=='artificial' else 1)
  cnt=sum(n for _,n in contributing)
  assert cnt==nfkc['target'][k]==full['heads'][k] and A[k]==near(cnt,d)
 # All remaining original possible carrier rows charged, including ligatures, apostrophes and dashes.
 return up(ipm(sum(R.values()),d)),dict(known_full_denominator=d,historical_lookup_NFKC_matches=nfkc['hits'],exact_contributors=[z for z in nfkc['witnesses'] if z[0] in A],original_raw_union=x['native_reread_rows'])
sub16,e16=sub('2016');sub18,e18=sub('2018')
pins=[]; model='stage643:model:fac:en:latin-pivot:artifex'; items={}
for word,pos,line,proofnum,term in [('artificial ice','noun',811011,2,'artificialice'),('artificialness','noun',183480,1,'artificialness'),('unartificial','adj',730848,1,'unartificial')]:
 ref=word+'\t'+pos; native,=[z for z in lex if z['word']==word and z['pos']==pos]
 assert native['line']==line and len(native['senses'])==proofnum
 d,j=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:fac' AND json_extract(payload,'$.reference')=?",(ref,))
 pins.append(j);assert d['v181_whole_typed_model']==model and d['source_articles']==1 and not d['supplementary_slots'] and len(d['slots'])==proofnum
 for i,(l,k) in enumerate(zip(d['slots'],native['senses'])):
  assert l['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',line,i,native['sha256'],k['id']]
  assert l['glosses']==k['glosses'] and l['status']=='documented_formation_admission_separate' and not l['holds']
 if term=='artificialice':
  assert not native['forms']
  assert 'artificial' in native['etymology_text'] and 'ice' in native['etymology_text']
 variant=bp[term];count=sum(variant['spellings'].values());assert count==variant['raw_shell_count']
 bins=be[term] if term=='artificialice' else variant
 c1=sum(min(z[1:]) for z in bins['cooccurrence_bins']); assert c1==bins['cooccurrence_upper_token_count']
 if term=='artificialice':assert c1==737
 pat=variant['maximum_character_shell_only']
 Ba=up(ipm(count+c1,95796123)+sum(v for k,v in b.items() if pat in norm(k)))
 w={}
 for k in (term,'split-artificial'):
  z=ww[k]; assert z['raw_count']==sum(r[2] for r in z['raw_exact'])
  for t in z['raw_exact']:
   assert w.get(t[0],t)==t;w[t[0]]=t
 U0=up(ipm(sum(z[2] for z in w.values()),1774340186)+sum(v for k,v in u.items() if 'artificial' in norm(k)))
 rawS=(sub16+sub18)/2 if term=='artificialice' else D(0)
 items[ref]=dict(BNC_upper=str(Ba),UK_upper=str(U0),optional_subtitle_comparison_upper_IPM=[str(sub16),str(sub18)] if term=='artificialice' else None,F_upper=cap([Ba,U0,rawS]),
    BNC_compatible_split_upper_token_count=c1,UK_complete_artificial_family_raw_tokens=sum(t[2] for t in w.values()),
    native_whole_article=[line,native['sha256']],comparison_only=True)
R=[];subsrc=(ss['2016']['source'],ss['2018']['source']);Q='stage643_current_recorded_pool'
for tab in ('stage643_model_rank','stage643_working_rank'):
 r,rp=get(tab,'model=?',(model,));q,qp=get(Q,'rank_table=? AND model=?',(tab,model)); ar,ap=get('stage643_original_cap_model_disposition','rank_table=? AND model=?',(tab,model))
 assert q['status']==r['current_recorded_pool_status']=='recorded_competitor_not_strictly_bounded' and not r['new_or_changed_model_competitor_coverage_requires_recheck'] and not (r['open_internal_competitors'] or r['open_prior_competitors'])
 assert q['recorded_competitors']==ar['recorded_competitors'] and len(q['recorded_competitors'])==5
 win='et11:lexeme:1171';wc,=[w for w in r['documented_candidates'] if w['lexeme']==win]
 assert wc['typed_frequency'] and wc['F'][0]==q['representative_F_lower']==47.97640426229724
 old={x['candidate']:x['nonpoint_sources'] for x in ar['external_blocker_source_intervals']};d={}
 for ref,v in items.items():
  prof=old[ref];assert prof[bn]==prof[uk]==[0,None] and [prof[z] for z in subsrc]==([[0,None],[0,None]] if ref.startswith('artificial ice') else [[0,0.],[0,0.]])
  d[ref]={**v,'original_source_IPM':prof}
 assert {z[1] for z in q['unbounded_or_overlapping_recorded_competitors']}==set(d)
 new=[z[:3]+[d[z[1]]['F_upper']] if z[1] in d else z for z in q['recorded_competitors']]
 mx=max([z[-1] for z in new]+[a['F'][1] for a in r['documented_candidates'] if a['lexeme']!=win])
 assert mx<wc['F'][0],(mx,wc['F'][0],d)
 R.append(dict(rank_table=tab,model=model,winner=win,F=wc['F'],live_rank_sha256=rp[-1],live_q_sha256=qp[-1],live_edges=q['recorded_competitors'],held_edges=q['unbounded_or_overlapping_recorded_competitors'],new_edges=new,maximum_possible_F=mx,archive_locks=[ap,*pins],recorded_only=True,coverage_complete=False,global_certified=False,proof={'comparisons':d,'subtitle_within_source_exact_duplicate_preimages':[e16,e18],'source_points_written':False}))
print(json.dumps(dict(records=R,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
