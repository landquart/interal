"""Conservative D270 -> recorded-only STRUCT and SOLU result checks; no db writes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,BA,*data=map(Path,sys.argv[1:]);assert len(data)==6
c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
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
 bb=up(bn,95796123)+sum(x[1] for x in oldBa);ww=up(wn,1774340186); ee={y:up(ss[y],ds[y]) for y in ds}
 u=(math.log1p(bb)+math.log1p(ww)+math.log1p(sum(ee.values())/2))*100/(3*math.log(301))
 return dict(all_aliases_charged=forms,extra_triple_phrase_component_mass=separator_anchors,physical_bound_counts={B:bn,W:wn,**{S(y):v for y,v in ss.items()}},
  native_bounds={B:[0,bb],W:[0,ww],**{S(y):[0,v] for y,v in ee.items()}},all_cuts=cuts,F_max=u,
  approved_bnc_padding=oldBa,matched_uk_raw_rows=list(rw.values()),raw_BNC_joined=rb,source_components_not_claimed_as_lexical_points=True)
entries={
 'construction barrel':(1222147,['constructionbarrel','constructionbarrels'],()),
 'constructio ad sensum':(505316,['constructioadsensum'],('sensum',)),
 'praegnans constructio':(1037409,['praegnansconstructio','pregnansconstructio'],()),
 'continuing resolution':(891848,['continuingresolution','continuingresolutions'],()),
 'resolutionist':(None,['resolutionist','resolutionists'],()),
 'superresolution':(None,['superresolution','superresolutions'],()),
 'self-destruction':(203476,['selfdestruction','selfdestructions'],())}
num={k:numeric(forms,anc) for k,(ix,forms,anc) in entries.items()}
rows=[];holds=[]
for fam,sfx,cid,wr,parents in [('struct','constructio',11275,'construction',[('prefix:together:con',[145,164]),('prefix:again:re',[152])]),
 ('solu','resolutio',10824,'resolution',[('prefix:back:re',[126])]),('struct','destructio',11282,'destruction',[('prefix:away:de',[])])]:
 target=model(fam,'latin-pivot:'+sfx)
 for lane in ('stage643_model_rank','stage643_working_rank'):
  p,ph=rank(K,target);r,rh=rank(lane,target);winner,=[x for x in r['documented_candidates'] if x['word']==wr];floor=winner['F'][0]
  assert winner['lexeme']==p['documented_representative']==f'et11:lexeme:{cid}' and winner['typed_frequency'] and p['representative_F_lower']==floor
  assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
  assert [x[0] for x in r['open_external_competitors']]==[x[1] for x in p['recorded_competitors']]
  for q in r['documented_candidates']:
   if q!=winner:assert q['F'][1]<floor and q['lexeme']=='et11:lexeme:11284' and q['word']=='reconstruction'
  current=[]; archive_full={};ed={};ss={}
  for m,revs in parents:
   main=model(fam,m);a,ah=rank(K,main);ar,arh=rank(lane,main)
   assert not ar['open_internal_competitors'] and not ar['open_prior_competitors'] and not c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(lane,main)).fetchall()
   live=a['recorded_competitors']; current.extend(live)
   if not revs:
    assert not c.execute(f'select revision from {O}_history where legacy_model=?',(main,)).fetchall()
    ev,eh=get(O,'legacy_model=?',(main,));events={'unversioned_current_owner':eh};base=ev; sibling=None
   else:
    assert sorted(x[0] for x in c.execute(f'select revision from {O}_history where legacy_model=?',(main,)))==revs
    base=None;events={}; sibling=None
    for rv in revs:
     ev,eh=get(O+'_history','legacy_model=? AND revision=?',(main,rv));events[str(rv)]=eh
     if base is None:base=ev
     else:
      assert ev['predecessor_owner_events'] and json.loads(ev['original_rank'][lane][1])['recorded_competitors']==json.loads(base['original_rank'][lane][1])['recorded_competitors']
      sibling=model(fam,'latin-pivot:constructivus');sq,sqh=rank(K,sibling)
      assert ev['exact_scope_routing']['et11:membership:11285']==sibling
      live=live+sq['recorded_competitors'];current+=sq['recorded_competitors'];events['constructivus_q']=sqh
   assert ev['authority']==base['authority']=='user_direct_correction' and all(e['no_historical_membership_or_frequency_mutation'] and not e['comparator_arrays_copied_to_children'] for e in (ev,base))
   routed=[n for n,k in base['exact_scope_routing'].items() if k==target];scope,=routed
   binding,=c.execute('select b.model_id,m.lexeme_id,m.sense_id from binding b join membership m on b.membership_id=m.id where m.id=?',(scope,))
   n=int(scope.rsplit(':',1)[1]);assert binding==(target,f'et11:lexeme:{n}',f'et11:sense:{n}') and n in (11275,11284,11282,10824)
   a0,b0=map(json.loads,base['original_rank'][lane]);old=b0['recorded_competitors'];archive={};se={}
   for t in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
    t='stage643_'+t+'_disposition';o,oh=rank(t,main);archive[t]=oh
    if t.endswith('original_cap_model_disposition'):
     se={x['candidate']:x['nonpoint_sources'] for x in o['external_blocker_source_intervals']}
     final=o['recorded_competitors']
    assert o['recorded_competitors']==final
   if sfx=='destructio':
    g,gh=rank('stage643_v118_two_prior_exact_literal_rank_guards',main);assert g['old_protected_exclusion']=='et11:membership:11281' and g['exact_retired_external'][1]=='destroy'
    assert sorted(old+[g['exact_retired_external']])==sorted(final)
    ed['destroy']=dict(different_or_previously_excluded=True,proof_sha256=gh,original_exact_edge=g['exact_retired_external'],old_protected_exclusion=g['old_protected_exclusion'])
   else:assert old==final
   for x in old:
    assert x[0]=='external' and (x in live or x in p['recorded_competitors']);ref=x[1];head=ref.split('\t')[0]
    assert ref not in ed
    if head in entries:
     ix=entries[head][0];q=se[ref];assert set(q)==set(lock)
     # Keep any better original upper, only if computed directly on the same spelling scope without extra access claims.
     if head=='self-destruction':
      assert q[W]==[0,0.350553] and all(q[k]==[0,None] for k in q if k!=W)
     ce={};validation={}
     if '\t' in ref:
      e1,hh=census(fam,ref);ce={'v181_census_sha256':hh,'slots':e1['slots']}
      if ix and head not in ('constructio ad sensum','praegnans constructio'):
       zz=lex[ix]; a1,=e1['slots']; a2,=zz['senses']
       assert e1['source_articles']==1 and not e1['supplementary_slots'] and a1['source']==[Lh,ix,0,zz['sha_without_newline'],a2['id']] and a1['glosses']==a2['glosses']
       route,=a1['proofs'];assert a1['model']==target and route['anchors'][0]['scope']==f'et11:membership:{cid}' and a1['status']=='documented_formation_admission_separate'
       validation={'exact_source_line':ix,'native_formation':zz['etymology_text']}
      elif head=='superresolution':
       a1,=e1['slots'];assert a1['status']=='prior_exact_scope_hold' and a1['v156_exact_prior_holds'] and a1['conditional_formation']['semantic_identity_and_admission_open']
      elif head=='resolutionist':
       assert sorted(x['status'] for x in e1['slots'])==['documented_formation_admission_separate','prior_exact_scope_hold']
     elif ix and head in ('constructio ad sensum','praegnans constructio'):
      zz=lex[ix]; assert zz['word']==head and zz['pos']=='noun' and 'Latin' in zz['etymology_text'];validation={'native_line_and_hash':[ix,zz['sha_without_newline']],'native_formation':zz['etymology_text'],'broad_parent_uncertainty_preserved':True}
     ed[ref]=dict(edge=x,archived_source_caps=q,existing_archive_variant_not_new_admission=True,**num[head],**ce,**validation)
    elif x[3]<floor:
     ed[ref]=dict(edge=x,F_max=x[3],preserved_original_effective_bound=True)
    else:
     e1,hh=census(fam,ref);assert all(z['status']=='documented_formation_admission_separate' and z['model']==main and not z['holds'] for z in e1['slots'])
     ed[ref]=dict(edge=x,different_or_previously_excluded=True,v181_census_sha256=hh,slots=e1['slots'],only_retained_parent_terminal_route=True)
   archive_full[main]=dict(historical_rank_hashes=events,predecessor_rank_sha256=arh,predecessor_q_sha256=ah,all_original_archive_edges=final,archived=archive,current_predecessor_or_sibling_edges=live)
  assert sorted(current+p['recorded_competitors'])==sorted(v['edge'] for v in ed.values() if 'edge' in v)
  cap=max([d['F'][1] for d in r['documented_candidates'] if d!=winner]+[z['F_max'] for z in ed.values() if 'F_max' in z])
  record=dict(model=target,rank_table=lane,winner=winner['lexeme'],F=winner['F'],F_lower=floor,live_q_sha256=ph,live_rank_sha256=rh,maximum_possible_F=cap,
    previous_exact_live_edges=p['recorded_competitors'],archived=archive_full,source_proofs=ed,recorded_only=True,coverage_complete=False,global_certified=False)
  (rows if cap<floor else holds).append(record)
print(json.dumps(dict(rows=rows,holds=holds,source_hashes={p.name:H(p.read_bytes()) for p in (L,BA,*data)},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
