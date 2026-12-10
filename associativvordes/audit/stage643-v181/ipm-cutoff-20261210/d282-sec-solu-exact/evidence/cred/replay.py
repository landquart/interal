"""Conservative D270 -> recorded-only STRUCT and SOLU result checks; no db writes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,BA,*data=map(Path,sys.argv[1:]);assert len(data)==3
c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def raw(p):return gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes()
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
forms={
'credibleness':('credibleness','crediblenesses'),
'discredible':('discredible',),
'incredibility':('incredibility','incredibilities'),
'incredibleness':('incredibleness','incrediblenesses'),
'incredibly':('incredibly',),
'indign':('indign','indigne'),
'indignify':('indignify','indignifies','indignified','indignifyde','indignifying'),
'indignatio':('indignatio',)}
P=Path(__file__).parent
def sha(p):
 if p.suffix=='.gz':return H(raw(p))
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
PIN='4d76701045748f60117014ec589bee3a4a412d3d2cbe55395ad346bce294b270'
PIN=sha(C)  # Outer apply enforces exact physical and logical parent receipt.
D268=P/'d268-proof.json.gz'
assert sha(D268)=='307a8d5bffe0cf2f28f6367a2d03f8f2d3747c960ab23718fa66b08d13f659ca'
D270=P/'d270-proof.json.gz'
D270SHA=sha(D270)
assert D270SHA=='e91f3420e0937f0ebf257262122112b2bae81279c339dd4d716c756106bcc218'
L2=J(D270)
source_paths=[L,BA,*data,P/'subtitle-map.json.gz',D268,D270]
assert sha(P/'d270-dictionary.json.gz')==L2['dictionary_extract_SHA']=='dc8bf0cd23285b0d5d575f3b697c7858ac5fd6d0fb7a65efb40b7fc66bd50b4e'
source_paths.append(P/'d270-dictionary.json.gz')
# Named candidate targeted evidence has no null or missing-source semantics: all lexical readings
# simultaneously charged, independently of model admissions. No other word's frequency copied.
st=J(P/'subtitle-map.json.gz'); num={k:numeric(v) for k,v in forms.items()}
h=num['incredibly']; h['literal_overlap_pinned']={}
for y in ds:
 z=st[y]; k=z['targets']['incredibly']; assert z['denominator']==z['producer_valid_mass']==ds[y] and z['approved_sha']==lock[S(y)]
 o,=k['contributors']; nar,= [a for a in s[y]['incredibly']['joined_raw'] if a[1]=='incredibly']; nap,=[a for a in s[y]['incredibly']['joined_approved'] if a[1]=='incredibly']
 assert o==nar and o[2]==nap[2]==k['literal_overlap'] and nap[1]==o[1] and float(nap[3])==k['approved_ipm'] and k['rounded_match_approved']
 assert k['approved_ipm']==round(o[2]*1e6/ds[y],6)
 h['literal_overlap_pinned'][y]=dict(subtracted_count=o[2],original_exact_raw_row=o,approved_row=nap)
 h['physical_bound_counts'][S(y)]-=o[2];h['native_bounds'][S(y)]=[0,up(h['physical_bound_counts'][S(y)],ds[y])]
def F(z):return 100/(3*math.log(301))*(math.log1p(z[B][1])+math.log1p(z[W][1])+math.log1p(sum(z[S(y)][1] for y in ds)/2))
h['F_max']=F(h['native_bounds'])
native_entries={
'credibleness\tnoun':(184242,'From credible + -ness.','documented_formation_admission_separate'),
'discredible\tadj':(901399,'From dis- + credible.','prior_exact_scope_hold'),
'incredibility\tnoun':(120217,'From Latin incredibilitas','undecided'),
'incredibleness\tnoun':(120218,'From incredible + -ness.','documented_formation_admission_separate'),
'incredibly\tadv':(120216,'From incredible + -ly.','documented_formation_admission_separate')}
cr=model('cred','latin-pivot:credibilis');dr=model('dign','prefix:negative:in')
Cparent=model('cred','prefix:negative:in'); Dchild=model('dign','latin-pivot:indignatio'); D2child=model('dign','latin-pivot:indignitas')
ct={}
for ref,(n,edge,status) in native_entries.items():
 z=lex[n]; w,po=ref.split('\t'); assert z['word']==w and z['pos']==po and edge in z['etymology_text']
 p,hsh=census('cred',ref); assert len(p['slots'])==len(z['senses']) and not p['supplementary_slots'] and p['source_articles']==1
 # Absence of extra explicit glossary doesn't establish absence of other source editions.
 alt,ah=get('stage643_v158_alternate_source_census','id=?',(p['v158_alternate_source_census_key'],));assert alt['reference']==ref and all(a['word']==w and a['pos']==po for a in alt['source_articles'])
 for i,(l,r) in enumerate(zip(p['slots'],z['senses'])):
  assert l['source']==[Lh,n,i,z['sha_without_newline'],r['id']] and l['glosses']==r['glosses'] and l['status']==status
  assert (l.get('model')==cr) if status=='documented_formation_admission_separate' else not l.get('model')
  assert bool(l['holds'])==(status=='prior_exact_scope_hold')
 ct[ref]=dict(native_article_id=n,dictionary_header_SHA=z['sha_without_newline'],all_slots=p['slots'],census_SHA=hsh,alternate_SHA=ah,all_alternate_articles=alt['source_articles'],source_forms=z['forms'],direct_evidence=z['etymology_text'])
# Five legacy rows retained, including the two separate credulus-branch bare forms. Their
# documented different terminal carrier is not substituted with a made-up new owner model.
split={'incredulous':'Borrowed from Latin incrēdulus','incredulosity':'From incredulous + -ity on the model of formations such as curiosity.'}
for k,v in split.items():
 o=L2['exact_heads_and_protected_senses'][k]; assert o['whole_frozen_donor']==v
o={}; rows=[];holds=[]
archive=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
for legacy,revs,target_ids in [(Cparent,(128,150),{3143:cr,3145:model('cred','latin-pivot:incredulitas')}),(dr,(126,147),{3769:Dchild,3770:dr,3772:D2child,3773:dr})]:
 events={}
 for rv in revs:
  px,hx=get(O+'_history','legacy_model=? AND revision=?',(legacy,rv));assert px['authority']=='user_direct_correction' and px['no_historical_membership_or_frequency_mutation'] and not px['comparator_arrays_copied_to_children']
  for pp in px['predecessor_owner_events']:assert events[pp['revision']][1]==pp['event_sha256']
  events[rv]=(px,hx)
 assert [x[0] for x in c.execute(f'select revision from {O}_history where legacy_model=? order by revision',(legacy,))]==list(revs)
 actual={}
 for z in events.values():actual.update(z[0]['exact_scope_routing'])
 assert {int(k.split(':')[-1]):v for k,v in actual.items()}==target_ids
 for n,m in target_ids.items():
  rr,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(f'et11:membership:{n}',))
  assert rr==(f'et11:membership:{n}',f'et11:lexeme:{n}',f'et11:sense:{n}',m)
 o[legacy]=events
for lane in ('stage643_model_rank','stage643_working_rank'):
 for m,legacy,n,floor in [(cr,Cparent,3143,55.31032132680324),(dr,dr,3770,12.810882831493998)]:
  r,rh=rank(lane,m);p,ph=rank(K,m);assert p['status']=='coverage_recheck_required' and not p['global_certified'] and not p['coverage_complete']; assert r['new_or_changed_model_competitor_coverage_requires_recheck']; assert p['documented_representative']==f'et11:lexeme:{n}' and p['representative_F_lower']==floor
  assert not r['open_internal_competitors'] and not r['open_prior_competitors'] and not c.execute('SELECT 1 FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(lane,m)).fetchone()
  rs=[candidate for candidate in r['documented_candidates'] if candidate['lexeme']==p['documented_representative']]
  assert len(rs)==1 and rs[0]['typed_frequency'] and rs[0]['F'][0]==floor
  docs={x['lexeme']:x['F'][1] for x in r['documented_candidates'] if x['lexeme']!=p['documented_representative']};assert all(k<floor for k in docs.values())
  ap={}; ro={}
  for k in set((m,legacy)):
   ap[k]={}; ro[k]=None
   for tab in archive:
    z,zh=rank(tab,k); site=z['recorded_competitors']
    if ro[k] is None:ro[k]=site
    assert ro[k]==site
    ap[k][tab]=zh
  hist={}
  for rv,(ev,eh) in o[legacy].items():
   rk,qp=ev['original_rank'][lane];assert json.loads(qp)['recorded_competitors']==ro[legacy]
   hist[rv]=dict(event_SHA=eh,rank_SHA=H(rk.encode()),pool_SHA=H(qp.encode()))
  ref={}
  for site,v in [(k,ro[k]) for k in sorted(ro)]+[('live',p['recorded_competitors'])]:
   for slot,x in enumerate(v):ref.setdefault(x[1],[]).append([site,slot,x])
  for a,f in r['open_external_competitors']:assert any(x[2][2]==f for x in ref[a] if x[0]=='live')
  cases={}; caps={}
  if m==cr:
   assert set(ref)=={'credibleness\tnoun','discredible','discredible\tadj','incredibility','incredibility\tnoun','incredibleness\tnoun','incredibly\tadv','incredulosity','incredulous'}
   # Rhetorical source uses -bilitas; conservative full noun bound protects both unresolved
   # glosses. Bare/typed discredible retained independently; broad head mass bounds both.
   for k,x in ref.items():
    if k in split:
     cc=L2['exact_heads_and_protected_senses'][k]
     cases[k]=dict(scope_rows=x,old_source_branches_preserved=True,basis='Exact complete frozen distinct credulus carrier, retained legacy comparator',frozen=cc,publisher=L2['publisher_evidence']);continue
    head=k.split('\t')[0]; nk={'discredible':'discredible\tadj','incredibility':'incredibility\tnoun'}.get(k,k)
    caps[k]=num[head]['F_max'];cases[k]=dict(scope_rows=x,exact_metadata=ct[nk],bounded_full_spelling_including_all_POS=True,frequencies=num[head])
  else:
   assert set(ref)=={'indign','indignatio','indignify'}
   prev,=[x for x in J(D268)['rows'] if x['rank_table']==lane and x['model']==Dchild]
   assert prev['archived_full_comparator_roster']==ro[legacy] and prev['archived']==ap[legacy] and prev['predecessor_q_sha256']==ph and prev['predecessor_rank_sha256']==rh
   for k,x in ref.items():
    proof=prev['source_proofs'][k]
    caps[k]=proof['F_max'] if k=='indignatio' else num[k]['F_max']
    cases[k]=dict(scope_rows=x,prior_D268_source=proof,frequency_cap=caps[k],basis='D268 exact finite rhetoric-head cap' if k=='indignatio' else 'Conservative all spelling and arbitrary splits still overlap; different from both owner children but compatible with this parent',current_envelope=None if k=='indignatio' else num[k])
  maximum=max(*docs.values(),*caps.values());out=dict(model=m,rank_table=lane,winner=p['documented_representative'],F=rs[0]['F'],F_lower=floor,maximum_possible_F=maximum,recorded_only=True,coverage_complete=False,global_certified=False,live_q_sha256=ph,live_rank_sha256=rh,archived=ap,archive_rows=ro,owner_originals=hist,source_proofs=cases,competing_documented=docs)
  if maximum<floor:rows.append(out)
  else:holds.append(out)
assert len(rows)==len(holds)==2
print(json.dumps(dict(rows=rows,holds=holds,reference_SQLite=PIN,source_hashes={p.name if p.name!='proof.json' else p.parent.name+'/proof.json':sha(p) for p in source_paths},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
