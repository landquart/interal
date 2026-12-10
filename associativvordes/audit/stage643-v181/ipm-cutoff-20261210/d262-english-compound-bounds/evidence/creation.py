"""Read-only exact EN creatio rank proof with original pooled document-bin and terminal caps."""
from pathlib import Path
import gzip,decimal,hashlib,json,sqlite3,sys,unicodedata
src,path,approved=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def abc(p):return gzip.decompress(p.with_name(p.name+".gz").read_bytes())
def j(p):return json.loads(p.read_bytes() if p.exists() else abc(p))
D='70f018f0add13b646addf4237ac4812d6edc3105a9e1534f3961609c6975811e'

pins={k:hashlib.sha256(abc(path/(k+'.json'))).hexdigest() for k in ('bnc','dict','hermit','uk')}
assert pins['bnc']=='406343d9835676f889718bf18038dc8ab9dcf57f563aef98f9c82bd9a00e599d'
assert pins['dict']=='2f114276c9f29f1300d3b82f758929b95420e0744cb118314be6b3d0cc00e01f'
assert pins['hermit']=='8de56a940008ff1e1e6426b7d177d413cb049acdb0de25254ccdfdfcf82f189d' and pins['uk']=='108a9b4078b129610f80ad59ae322732a690dff43bef0900fc1b76c09bf8b926'
b,l,s,u=[j(path/(k+'.json')) for k in ('bnc','dict','hermit','uk')]
t=path/'bnc-exact-phrase.json'
explicit=j(t);assert hashlib.sha256(abc(t)).hexdigest()=='f3fbff70ab2fd7578176ef340b1eb0262e877507acbe0d38940a9167f4272ec0'
if explicit is not None:pins['bnc-exact-phrase']=hashlib.sha256(abc(t)).hexdigest()
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
V='stage643_v181_reconciled_census';Q='stage643_current_recorded_pool'
m='stage643:model:cre:en:latin-pivot:creatio';FLOOR=62.63556903029385
subjects={'creation story\tnoun':(1443241,1,'f274959300c798381b274c45a8dc968b665266ebdf02fc3137f39d4ca83b9f9a'),
'loan creation\tnoun':(1055030,2,'42571afd130f89b2af8f5b16b66443bcdf5a94b68a4ff342722aec59c0335917'),
'creational\tadj':(367111,1,'3b1b100c5f2a2ba6d9fae279ef6518493d4440918280ddb48e4668e2ef684624'),
'decreation\tnoun':(88517,1,'b6c13ce26397e356eeb85be119c51327d85b440870d7b110d41fed3ee1d68a6a')}
dct={}
for ref,(n,slots,k) in subjects.items():
 w,pos=ref.split('\t');head,=[a for a in l if a['word']==w and a['pos']==pos]
 assert head['line']==n and len(head['senses'])==slots
 v,vh=p(V,'id=?',(k,));assert v['reference']==ref and len(v['slots'])==slots and not v['supplementary_slots']
 for ix,(r,sense) in enumerate(zip(v['slots'],head['senses'])):
  assert r['source'][1:]==[n,ix,head['sha256'],sense['id']]
  assert r['status']==('prior_exact_scope_hold' if ' ' in w else 'documented_formation_admission_separate')
 dct[ref]=dict(article_id=n,SHA=head['sha256'],senses=[(i,x['id'],x['glosses']) for i,x in enumerate(head['senses'])],forms=head['forms'],census=k,census_SHA=vh,prior_statuses=[r['status'] for r in v['slots']])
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
schemes={'creation story\tnoun':('creation story','creation stories','creationstor'),'loan creation\tnoun':('loan creation','loan creations','loancreat'),
'creational\tadj':('creational',None,'creational'),'decreation\tnoun':('decreation','decreations','decreation')}
def original(a,z,sh):
 x=b[a]; y=b[z] if z else None; raw=x['spellings']
 assert x['maximum_character_shell_only']==sh and sum(raw.values())==x['raw_shell_count']
 if y is not None:assert all(w in raw and raw[w]==q for w,q in y['spellings'].items())
 def bins(x):
  if x is None:return {}
  assert x['cooccurrence_upper_token_count']==sum(min(q[1:]) for q in x['cooccurrence_bins'])
  return {r[0]:r[1:] for r in x['cooccurrence_bins']}
 n,bins2=bins(x),bins(y);same=n.keys()&bins2.keys()
 assert all(n[i][0]==bins2[i][0] for i in same)
 # Both alternatives consume the same singular first-side base in each
 # bin. Sum each second side then take one min to avoid counting the first twice.
 cc=sum(min((n.get(i) or bins2[i])[0],n.get(i,[0,0])[1]+bins2.get(i,[0,0])[1]) for i in sorted(n.keys()|bins2.keys()))
 assert cc>0
 ad=sum(v for w,v in app if sh in norm(w))
 return ceil(d(cc+sum(raw.values()))*1000000/95796123+ad),dict(joined_native_count=sum(raw.values()),split_bin_upper_count=cc,approved_joined_ipm=str(ad),pattern=sh)
uk=u['targets'];assert (u['raw_total'],u['raw_rows'],u['inferred_denominator'])==(2128165157,10938989,1774340186)
projections={}
for rank in ('stage643_model_rank','stage643_working_rank'):
 r,rh=p(rank,'model=?',(m,));live,lh=p(Q,'rank_table=? AND model=?',(rank,m))
 dc,elsewhere=r['documented_candidates'];assert dc['F']==[FLOOR,FLOOR] and dc['typed_frequency'] and live['representative_F_lower']==FLOOR
 assert elsewhere['lexeme']=='et11:lexeme:3088' and elsewhere['F'][1]<FLOOR and r['documented_representative']=='et11:lexeme:3078'
 assert live['status']=='recorded_competitor_not_strictly_bounded' and not live['coverage_complete'] and not live['global_certified']
 assert not r['open_prior_competitors'] and not r['open_internal_competitors']
 ar={};rows=live['recorded_competitors'];old_b=None
 assert len(rows)==6 and set(x[0] for x in rows)=={'external'} and set(x[1] for x in rows if x[3]>=FLOOR)==set(subjects)
 for tab in A:
  z,zh=p(tab,'rank_table=? AND model=?',(rank,m));ar[tab]=zh
  assert [x[:3] for x in z['recorded_competitors']]==[x[:3] for x in rows]
  if old_b is None:old_b={v['candidate']:v['nonpoint_sources'] for v in z['external_blocker_source_intervals']}
 nout={}
 for ref,(a,z,sh) in schemes.items():
  B,bs=original(a,z,sh);caps=old_b[ref]
  if ' ' in a:
   if explicit is not None:
    bn=explicit['splits'][a]
    assert bn['count']==sum(min(r[1:]) for r in bn['bin_rows'])
    for k,q in explicit['raw_rows'][sh].items():assert b[a]['spellings'][k]==q
    B=ceil(d(bn['count']+bs['joined_native_count'])*1000000/95796123+d(bs['approved_joined_ipm']))
    bs['looser_lookup_inclusive_split_bin_count']=bs['split_bin_upper_count'];bs['split_bin_upper_count']=bn['count']
   k=a.replace(' ','')
   pool={r[0]:r for r in uk[k]['raw_exact']};uadd=dict(uk[k]['approved_exact'])
   for rec in uk['split-creation']['raw_exact']:
    # Every variant has exact normalized creation/creations in the split case.
    if forms(rec[1])&{'creation','creations'}:pool[rec[0]]=rec
   uadd.update((w,q) for w,q in uk['split-creation']['approved_exact'] if norm(w) in {'creation','creations'})
   uc=sum(r[2] for r in pool.values()); ua=sum(uadd.values())
   U=ceil(d(uc+ua)*1000000/1774340186);web=cat(U)
   sub={};subfull={}
   for year,sg in s.items():
    sr=[r for r in sg['native_reread_rows'] if norm(r[1]) in {'creation','creations'} or sh in norm(r[1])]
    sl=[r for r in sg['approved_hits'] if norm(r[1]) in {'creation','creations'} or sh in norm(r[1])]
    assert sr
    den=sg['normative_denominator']
    rc={r[1]:r[2] for r in sr}
    exact=(rc['creation']+rc['creations'])
    selected,=[d(r[2]) for r in sl if r[1]=='creation']
    assert (d(exact)*1000000/den).quantize(d('0.000001'))==selected
    # Positive same-transcript exact singular/plural preimage is identical.
    # Other possible variants and reconstructed display entries still padded.
    score=d(sum(v[2] for v in sr))*1000000/den
    sub[year]=ceil(score+sum(d(v[2]) for v in sl if v[1]!='creation'))
    subfull[year]=ceil(score+sum(d(v[2]) for v in sl))
   S=sum(sub.values())/2
   extra=dict(UK_IPM_upper=str(U),UK_joined_and_split_original_count=uc,UK_approved_deliberately_double_padded_count=ua,subtitle_deduplicated_exact_preimage_IPM={k:str(v) for k,v in sub.items()},subtitle_independently_double_padded_IPM={k:str(v) for k,v in subfull.items()})
  else:
   appends=[d(str(v[1])) for k,v in caps.items() if 'hermit_' in k];assert len(appends)==2
   S=sum(appends)/2;web=d(100);extra=dict(web_IPM_upper=None,archived_source_caps=caps)
  floor=ceil((cat(B)+cat(S)+web)/3)
  nout[ref]=dict(**bs,**extra,BNC_IPM_upper=str(B),F_upper=str(floor),strict=floor<d(str(FLOOR)))
 projections[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,all_original_edges=rows,archive_SHAs=ar,candidate_bounds=nout)
print(json.dumps(dict(schema='interal-d260-creatio-live-rank-original-wordform-bounds/1',reference_SQLite=D,receipt_SHAs=pins,model=m,projections=projections,F_floor=FLOOR,incumbent='et11:lexeme:3078',exact_frozen_roster=dct,all_four_strict=all(a['strict'] for r in projections.values() for a in r['candidate_bounds'].values()),archives_preserved=True,membership_changes=0,source_interval_changes=0,coverage_complete=False,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
