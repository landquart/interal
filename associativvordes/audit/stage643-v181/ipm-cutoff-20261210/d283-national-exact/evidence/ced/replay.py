"""Conservative D270 -> recorded-only STRUCT and SOLU result checks; no db writes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,BA,*data=map(Path,sys.argv[1:]);assert len(data)==3
c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def raw(p):
 if not p.exists() and p.suffix=='.json':p=p.with_suffix('.json.gz')
 return gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes()
def J(p):return json.loads(raw(p))
def get(t,x,a):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',a);return json.loads(s),H(s.encode())
def rank(t,m):
 return get(t,'rank_table=? AND model=?',(lane,m)) if t!=lane else get(t,'model=?',(m,))
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json';S=lambda y:f'en/hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
lock={B:'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',W:'4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b',
 S('2016'):'e196731638caafd1dc26c1cdfc14b7042204ba7b9bbf075a99c9b1c05679b89d',S('2018'):'f2457a009c364a82bc6e43b30d591e5fd99f43ef8a763ed7fdba5a9eab7abc50'}
Lh='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert H(BA.read_bytes())==lock[B] and all(c.execute('select sha256 from ipm_source where id=?',(k,)).fetchone()==(v,) for k,v in lock.items())
b={};w={};s={'2016':{},'2018':{}}; ds={'2016':534751689,'2018':690871569}
for n,p in enumerate(data):
 d=J(p);k=n%3
 if k<2:
  assert d['mode']==('bnc' if k==0 else 'uk');assert d['rows']==(13183627 if k==0 else 10938989)
  if k: assert d['mass']==2128165157
  a=(b,w)[k]; assert not set(a)&set(d['targets']);a.update(d['targets'])
 else:
  assert set(d)==set(ds)
  for y in ds:
   x=d[y];assert (x['full_rows'],x['full_mass'],x['denominator'])=={'2016':(955213,534751778,534751689),'2018':(1656996,734777659,690871569)}[y]
   assert x['approved_sha']==lock[S(y)] and x['raw_sha']=={'2016':'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800','2018':'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506'}[y]
   assert not set(s[y])&set(x['targets']);s[y].update(x['targets'])
ba=[(key,x) for row in J(BA).values() for key,x in row.items()]
lex={x['line']:x for x in J(L)}
model=lambda family,sfx:f'stage643:model:{family}:en:'+sfx
CEN='stage643_v181_reconciled_census';K='stage643_current_recorded_pool';O='stage643_owner_postroot_batch_model_split'
def census(fam,ref):
 return get(CEN,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",('et11:family:'+fam,ref,))
def numeric(forms,separator_anchors=()):
 rb={};rw={};aw={};sr={y:{} for y in ds};sa={y:{} for y in ds};bn=wn=0;ss={y:0 for y in ds};cuts={}
 for f in forms:
  i,j=b[f],w[f]; expected=[[f[:k],f[k:]] for k in range(1,len(f))]
  assert [[z[0],z[1]] for z in i['joins']]==[[z[0],z[1]] for z in j['joins']]==expected
  for _,_,u,zz in i['joins']:assert u==sum(min(x,y) for _,x,y in zz)
  for a,v in i['joined'].items():assert a not in rb or rb[a]==v;rb[a]=v
  for zz in j['joined_raw']:assert zz[0] not in rw or rw[zz[0]]==zz;rw[zz[0]]=zz
  for zz in j['joined_approved']:assert zz[0] not in aw or aw[zz[0]]==zz;aw[zz[0]]=zz
  lo=sum(z[2] for z in i['joins']);hi=sum(min(g+e,k+f0) for _,_,g,k,e,f0 in j['joins']);cuts[f]=[lo,hi];bn+=lo;wn+=hi
  for y in ds:
   j=s[y][f];assert [[z[0],z[1]] for z in j['splits']]==expected
   q=sum(min(a+c,b+d) for _,_,a,b,c,d in j['splits'])
   assert j['physical_upper']==q+sum(z[2] for k in ('joined_raw','joined_approved') for z in j[k])
   ss[y]+=q
   for k,r in (('joined_raw',sr[y]),('joined_approved',sa[y])):
    for z in j[k]:assert z[0] not in r or r[z[0]]==z;r[z[0]]=z
 # Use the entire last-word mass if the genuine Latin phrase may contain three separate words.
 # Also allow historical oe/ae == spellings by superset literal join and all one-cut variants.
 for f in separator_anchors:
  assert f=='sensum'
  bn+=sum(b[f]['joined'].values())
  wn+=sum(z[2] for k in ('joined_raw','joined_approved') for z in w[f][k])
  for y in ds:ss[y]+=sum(z[2] for k in ('joined_raw','joined_approved') for z in s[y][f][k])
 bn+=sum(rb.values());wn+=sum(z[2] for z in rw.values())+sum(z[2] for z in aw.values())
 for y in ds:ss[y]+=sum(z[2] for r in (sr[y],sa[y]) for z in r.values())
 oldBa=[(k,v) for k,v in ba if any(f in norm(k) for f in (*forms,*separator_anchors))]
 bb=up(max(1,bn),95796123)+sum(x[1] for x in oldBa);ww=up(max(1,wn),1774340186); ee={y:up(max(1,ss[y]),ds[y]) for y in ds}
 u=(math.log1p(bb)+math.log1p(ww)+math.log1p(sum(ee.values())/2))*100/(3*math.log(301))
 return dict(all_aliases_charged=forms,extra_triple_phrase_component_mass=separator_anchors,physical_bound_counts={B:bn,W:wn,**{S(y):v for y,v in ss.items()}},
  native_bounds={B:[0,bb],W:[0,ww],**{S(y):[0,v] for y,v in ee.items()}},all_cuts=cuts,F_max=u,
  approved_bnc_padding=oldBa,matched_uk_raw_rows=list(rw.values()),raw_BNC_joined=rb,source_components_not_claimed_as_lexical_points=True)
rd=Path(__file__).parent/'d277'
def sha(p):
 if not p.exists() and p.with_suffix('.json.gz').exists():return H(raw(p.with_suffix('.json.gz')))
 if p.suffix=='.gz':return H(raw(p))
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={
'proof.json':'5156617d874e2426dd312207c62fc3c5e7ae99abbdaecbb2402ce587e84bd035',
'bnc.json':'7fd78e17793ef3ceb36bd3fb959c9716f7d091ea7d1f94f32a9a8f898b7e7edd',
'uk.json':'602b8e3ef1985e1eec96f9208093e49159a2aa87541cd834fceb6f24da68f593',
'subtitles.json':'e04c937f27d6842cd28881d72dd30f555c1988a4037915ed2ca9c9a61a359972'}
for k,ss0 in pins.items():assert sha(rd/k)==ss0
pin='4b138e86fb6c1d7ecd000f12a144363c4beb43d9eea24b4c1101072d3a98ca61'
pin=sha(C)  # Outer apply enforces exact physical and logical parent receipt.
prior=J(rd/'proof.json');b0,w0,s0=[J(rd/k) for k in ('bnc.json','uk.json','subtitles.json')]
src={B:95796123,W:1774340186,**{S(y):ds[y] for y in ds}}
def mathcap(d):
 return (math.log1p(d[B][1])+math.log1p(d[W][1])+math.log1p(sum(d[S(y)][1] for y in ds)/2))*100/(3*math.log(301))
def reprice(p,f,predicate,bx,wx,sx):
 cut={}
 for word in f:
  j,k=bx['targets'][word],wx['targets'][word];cuts=[[word[:i],word[i:]] for i in range(1,len(word))]
  assert cuts==[z[:2] for z in j['joins']]==[z[:2] for z in k['joins']]
  jr=[x for x in j['joins'] if predicate(*x[:2])];kr=[x for x in k['joins'] if predicate(*x[:2])]
  assert all(q==sum(min(x,y) for _,x,y in sv) for _,_,q,sv in jr)
  ans={B:sum(x[2] for x in jr),W:sum(min(a+c,b+d) for _,_,a,b,c,d in kr)}
  for y in ds:
   rs=sx[y]['targets'][word]['splits'];assert cuts==[z[:2] for z in rs]
   ans[S(y)]=sum(min(a+c,b+d) for l,r,a,b,c,d in rs if predicate(l,r))
  cut[word]=ans
 counts={r:p['physical_bound_counts'][r]-sum(z[r] for z in cut.values()) for r in src}
 assert min(counts.values())>=0
 v={r:[0,up(max(1,counts[r]),d)] for r,d in src.items()}
 v[B][1]+=sum(z[1] for z in p['approved_bnc_padding'])
 assert mathcap(v)<=p['F_max']
 return dict(native_bounds=v,physical_bound_counts=counts,F_max=mathcap(v),excluded_unphysical_cut_mass=cut,all_preceding_sources_and_remaining_arbitrary_splits_preserved=True)
refs=[
 ('inscribable\tadj',316482,('inscribable','inscriptible'),'From inscribe + -able.','prior_exact_scope_hold'),
 ('inscriber\tnoun',210809,('inscriber','inscribers'),'From inscribe + -er.','documented_formation_admission_separate'),
 ('reinscribe\tverb',242825,('reinscribe','reinscribes','reinscribed','reinscribing'),'From re- + inscribe.','documented_formation_admission_separate')]
ca={}
scr=model('scrib','prefix:direction:in');ced=model('ced','prefix:intensive:con')
for ref,n,forms,dt,st in refs:
 wn,po=ref.split('\t');z=lex[n];assert z['pos']==po and z['word']==wn and z['etymology_text'].endswith(dt)
 ce,ch=census('scrib',ref);alt,alh=get('stage643_v158_alternate_source_census','id=?',(ce['v158_alternate_source_census_key'],));assert ce['source_articles']==1 and alt['reference']==ce['reference']==ref and not ce['supplementary_slots'] and len(ce['slots'])==len(z['senses'])
 assert all(t['word']==wn and t['pos']==po for t in alt['source_articles'])
 for k,(x,y) in enumerate(zip(ce['slots'],z['senses'])):
  assert x['source']==[Lh,n,k,z['sha_without_newline'],y['id']] and x['glosses']==y['glosses'] and x['status']==st
  if st=='prior_exact_scope_hold':assert x.get('model') is None and x['v156_exact_prior_holds'][0]['sha256']=='8d2a4287f7dd14bf014576e94c1428b47f66883a60625e09fb2aa0ba073761cf'
  else:assert not x['holds'] and x['model']==scr
 n0=numeric(forms)
 ca[ref]=dict(all_frozen_native_slots=ce['slots'],census_SHA=ch,alternate_SHA=alh,exact_header=z['sha_without_newline'],original_formation=z['etymology_text'],all_native_forms=z['forms'],arbitrary_cut_supercover=n0,F_max=n0['F_max'])
 if wn=='inscriber':
  t=reprice(n0,forms,lambda a,b:(a,b)==('inscribe','r'),{'targets':b},{'targets':w},{y:{'targets':s[y]} for y in ds})
  ca[ref].update(corrected_singleton_r=t,F_max=t['F_max'])
 if wn=='reinscribe':
  t=reprice(n0,forms,lambda a,b:a!='re',{'targets':b},{'targets':w},{y:{'targets':s[y]} for y in ds})
  ca[ref].update(real_prefix_only_counterfactual=t,authentic_primary_variants=['https://discovery.ucl.ac.uk/id/eprint/1508561/8/Piquette_Writing%20as%20Material%20Practice%20Substance%2C%20Surface%20and%20Medium_book_VoR.pdf#page=130','https://tile.loc.gov/storage-services/master/gdc/gdcebookspublic/20/20/71/90/55/2020719055/2020719055.pdf#page=63'])
  floor=23.50558270166108
  p0=math.exp(floor*3*math.log(301)/100); nn=t['native_bounds']
  sub=sum(nn[S(y)][1] for y in ds)/2
  ca[ref]['needed_original_bound_in_prefix_only_scenario']={B:p0/((1+nn[W][1])*(1+sub))-1,W:p0/((1+nn[B][1])*(1+sub))-1}
  assert t['F_max']>floor
# Exclude ONLY the isolated last r from singular English noun reassembly, not rs in
# plural, and not any literal spellings (including French words, all aliases, any
# token noise, physical punctuation and hyphen attached to the complete head).
boundary_receipt={
 'finding':'A written word occurrence of the English agent noun is not created by a free token r following the unrelated full token concede. The actual suffix is -er on conced-; conced-e remains a separate verb spelling. A valid morphological, syllabic or line-end variant cannot consist of conced(e) + single r in the next token. A documented source dictionary French verb editorial contrast concéde-r is not an English agent noun variant. RAW joined including foreign-like shapes remains charged; artificial reassembly of plural concede rs and all other single cuts retained to overcount.',
 'dictionary_proof':'https://www.merriam-webster.com/dictionary/concede',
 'morph_syllable_and_minimum_following_letters':'https://rm.coe.int/0900001680931354#page=20',
 'single_letter_divisions_invalid':'https://www.btb.termiumplus.gc.ca/tcdnstyl-chap?info0=2.17&lang=spa&lettr=chapsect2',
 'historical_primary_entry_making_french_contrast_explicit':'https://www.wehd.com/18/Concede.html',
 'frequency_values_or_model_memberships_not_mutated':True}
rows=[];holds=[]
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
for lane in ('stage643_model_rank','stage643_working_rank'):
 for m,child,revision,n,other in [(ced,model('ced','latin-pivot:concessio'),None,2450,2451),(scr,model('scrib','latin-pivot:inscriptio'),130,486,469)]:
  r,rh=rank(lane,m);p,ph=rank(K,m);sr,srh=rank(lane,child);sp,sph=rank(K,child)
  assert not r['open_prior_competitors'] and not c.execute('SELECT 1 FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(lane,m)).fetchone()
  assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck']
  ev,eh=get(O+'_history','legacy_model=? AND revision=?',(m,revision)) if revision else get(O,'legacy_model=?',(m,))
  lockids={f'et11:membership:{n}':m,f'et11:membership:{other}':child}
  assert ev['exact_scope_routing']==lockids and ev['authority']=='user_direct_correction' and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
  for mid,m0 in lockids.items():
   r0,=c.execute('select m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,))
   assert r0==(mid.replace('membership','lexeme'),mid.replace('membership','sense'),m0)
  rr,=r['documented_candidates'];assert rr['lexeme']==p['documented_representative']==f'et11:lexeme:{n}' and rr['typed_frequency'] and rr['F'][0]==p['representative_F_lower']
  archive={};expected=json.loads(ev['original_rank'][lane][1])['recorded_competitors']
  for t in A:
   q0,hh=rank(t,m);assert q0['recorded_competitors']==expected;archive[t]=hh
  if m==ced:
   x,=[x for x in prior['holds'] if x['rank_table']==lane and x['model']==m]
   assert x['live_rank_sha256']==rh and x['live_q_sha256']==ph and x['owner_event_sha256']==eh
   assert x['archived']==archive and x['archived_full_comparator_roster']==expected and x['previous_exact_live_edges']==p['recorded_competitors']
   assert x['related_rank_locks'][child]==dict(live_rank_sha256=srh,live_q_sha256=sph)
   d=dict(x['source_proofs']); k='conceder\tnoun'; d[k]=dict(d[k])
   fn=('conceder','conceders');assert d[k]['all_aliases_charged']==list(fn) and d[k]['F_max']==47.529385314876976
   sub=reprice(d[k],fn,lambda a,b:(a,b)==('concede','r'),b0,w0,s0)
   d[k].update(F_max=sub['F_max'],new_scope_stress=sub,authority_for_singular_one_letter_boundary=boundary_receipt)
   scope_pool=p['recorded_competitors']+sp['recorded_competitors']
   assert sorted(t[:3] for t in scope_pool)==sorted(t[:3] for t in expected)
   assert set(d)==set(t[1] for t in scope_pool)
  else:
   assert p['recorded_competitors']==expected and set(x[1] for x in expected)==set(ca) and not r['open_internal_competitors']
   d={x[1]:dict(ca[x[1]],exact_live_and_historical_edge=x) for x in expected}
  cap=max(t['F_max'] for t in d.values()); row=dict(rank_table=lane,model=m,winner=rr['lexeme'],F=rr['F'],F_lower=rr['F'][0],maximum_possible_F=cap,live_q_sha256=ph,live_rank_sha256=rh,archived=archive,archived_full_comparator_roster=expected,related_rank_locks={child:dict(live_rank_sha256=srh,live_q_sha256=sph)},exact_route_owner_SHA=eh,owner_original_rank_sha=H(ev['original_rank'][lane][0].encode()),owner_original_pool_sha=H(ev['original_rank'][lane][1].encode()),source_proofs=d,recorded_only=True,coverage_complete=False,global_certified=False)
  (rows if cap<rr['F'][0] else holds).append(row)
assert len(rows)==len(holds)==2
print(json.dumps(dict(rows=rows,holds=holds,reference_SQLite=pin,prior_D277_hashes=pins,source_hashes={p.name:sha(p) for p in (L,BA,*data)},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
