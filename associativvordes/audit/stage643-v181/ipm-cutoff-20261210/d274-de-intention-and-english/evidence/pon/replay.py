"""Conservative D270 -> recorded-only STRUCT and SOLU result checks; no db writes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,BA,M,U,HB,HW,HS16,HS18,*data=map(Path,sys.argv[1:]);assert len(data)==3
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
stress={}
for pp,k,N in [(HB,'bnc',13183627),(HW,'uk',10938989),(HS16,'2016',955213),(HS18,'2018',1656996)]:
 z=J(pp);assert z['mode']==k and z['rows']==N and z['targets']==['nonopposition','nonoppositions']
 stress[k]=z['new_raw_bucket_rows']
assert not stress['bnc'] and not stress['2016'] and not stress['2018']

submap=J(M);ukcomp=J(U); comph={}
assert ukcomp['mode']=='uk' and ukcomp['rows']==10938989 and ukcomp['mass']==2128165157
for y,d in submap.items():
 assert d['producer_valid_mass']==d['denominator']==ds[y] and d['approved_sha']==lock[S(y)]
 assert d['original_raw_sha']=={'2016':'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800','2018':'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506'}[y]
 for k,q in d['targets'].items():
  assert q['rounded_match_approved'] and round(sum(z[2] for z in q['contributors'])*1000000/ds[y],6)==q['approved_ipm']
  assert q['literal_overlap']==sum(z[2] for z in q['contributors'] if z[1]==k)
for k in ('non','oppose','opposition'):
 q=ukcomp['targets'][k];exact=sum(x[2] for x in q['joined_raw'] if x[1].isascii() and x[1].casefold()==k)
 assert exact<q['approved_count']<q['broad_count']
 comph[k]={'exact_ASCII_casefold_original_count':exact,'approved_rounded_count':q['approved_count'],'broad_physical_count':q['broad_count'],'historical_cleaner_membership_not_established':True}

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
   d0={k:q0['literal_overlap'] for k,q0 in submap[y]['targets'].items()}
   for a0,b0,a1,b1,a2,b2 in j['splits']:
    if a0 in d0:
     assert d0[a0]<=min(a1,a2) and round(a2*1000000/ds[y],6)==submap[y]['targets'][a0]['approved_ipm']
    if b0 in d0:
     assert d0[b0]<=min(b1,b2) and round(b2*1000000/ds[y],6)==submap[y]['targets'][b0]['approved_ipm']
   ss[y]+=sum(min(a+c-d0.get(x,0),b+d-d0.get(z,0)) for x,z,a,b,c,d in j['splits'])
   for k,r in (('joined_raw',sr[y]),('joined_approved',sa[y])):
    for z in j[k]:assert z[0] not in r or r[z[0]]==z;r[z[0]]=z
 linked={}
 if forms==['nonopposition','nonoppositions']:
  # Every accepted spacing branch still charged; only remove duplicate physical left capacity
  # and an independently source-traced singular-lemma/plural-surface overlap.
  import collections
  g=collections.defaultdict(list);oldb=0
  for f,z in zip(forms,['opposition','oppositions']):
   a,=[q for q in b[f]['joins'] if q[:2]==['non',z]]
   oldb+=a[2]
   for d,l,v in a[3]:g[d].append((l,v))
  assert all(len({q[0] for q in v})==1 for v in g.values())
  newb=sum(min(v[0][0],sum(q[1] for q in v)) for v in g.values())
  assert newb<=oldb
  bn-=oldb-newb
  wu=[]
  for f,z in zip(forms,['opposition','oppositions']):
   a,=[q for q in w[f]['joins'] if q[:2]==['non',z]];wu.append(a)
  assert wu[0][2]==wu[1][2] and wu[0][4]==wu[1][4]
  oldw=sum(min(a+c,b+d) for _,_,a,b,c,d in wu)
  neww=min(wu[0][2]+wu[0][4],sum(x[3]+x[5] for x in wu));assert neww<=oldw
  wn-=oldw-neww
  linked={'BNC_shared_non_by_document_length':[oldb,newb],'ukWaC_shared_non_left_physical_full_pool':[oldw,neww],'subtitle_proven_singular_lemma_to_plural_token_overlap':{}}
  stress_raw={k:sum(u[2] for u in vv) for k,vv in stress['uk'].items()}
  # No extra overlapping deductions: charge each altered split separately to the already
  # combined baseline, so the positive outward padding dominates joint alias reallocation.
  dh=sum(stress_raw.get(f,0) for f in forms)
  for f in forms:
   for a,b0,j,k,x,y in w[f]['joins']:
    dh+=min(j+x+stress_raw.get(a,0),k+y+stress_raw.get(b0,0))-min(j+x,k+y)
  assert dh>=0
  wn+=dh
  linked['UK_entity_decoding_stress_padding']={'all_additional_raw_bucket_counts':stress_raw,'physical_additive_stress_upper':dh,'BNC_and_both_subtitle_archives_extra_entity_rows':0}

  for y in ds:
   u0,=[q for q in s[y][forms[0]]['splits'] if q[:2]==['non','opposition']]
   u1,=[q for q in s[y][forms[1]]['splits'] if q[:2]==['non','oppositions']]
   assert u0[2]==u1[2] and u0[4]==u1[4] and u1[5]==0
   dut=submap[y]['targets'];v= dut['opposition']
   cross=sum(q[2] for q in v['contributors'] if q[1]=='oppositions')
   assert 0<cross<=u1[3] and v['literal_overlap']+cross<=u0[5]
   left=u0[2]+u0[4]-dut['non']['literal_overlap']
   rhs1=u0[3]+u0[5]-v['literal_overlap'];rhs2=u1[3]+u1[5]
   orig=min(left,rhs1)+min(left,rhs2);new=min(left,rhs1+rhs2-cross)
   assert new<=orig
   ss[y]-=orig-new
   linked['subtitle_proven_singular_lemma_to_plural_token_overlap'][y]=dict(old_separate_capacity=orig,union_capacity=new,verified_literal_overlap=cross,matched_raw_and_approved_subset=v['contributors'],preserved_upper_for_both_plural_and_singular=True)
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
 return dict(all_aliases_charged=forms,proven_linked_spelling_branch_envelopes=linked,extra_triple_phrase_component_mass=separator_anchors,physical_bound_counts={B:bn,W:wn,**{S(y):v for y,v in ss.items()}},
  native_bounds={B:[0,bb],W:[0,ww],**{S(y):[0,v] for y,v in ee.items()}},all_cuts=cuts,F_max=u,
  approved_bnc_padding=oldBa,matched_uk_raw_rows=list(rw.values()),raw_BNC_joined=rb,source_components_not_claimed_as_lexical_points=True)
fam='pon'; main=lambda z:model(fam,z)
owner='prefix:against:ob'; children=['latin-pivot:oppositio','latin-pivot:opponens']
expected={owner:('oppose',9140,['nonopposition','opponency\tnoun','opposeless\tadj','opposer\tnoun']),
          children[0]:('opposition',9141,['nonopposition\tnoun','oppositionist\tnoun']),
          children[1]:('opponent',9149,[])}
entries={
 'nonopposition':(428681,['nonopposition','nonoppositions'],'non- + opposition'),
 'opponency':(514761,['opponency','opponencies'],None),
 'opposeless':(244430,['opposeless'],'oppose + -less'),
 'opposer':(213453,['opposer','opposers'],'oppose + -er'),
 'oppositionist':(290437,['oppositionist','oppositionists'],'opposition + -ist')}
a='stage643_owner_postroot_batch_model_split'
ev,eh=get(a,'legacy_model=?',(main(owner),));assert not c.execute(f'select revision from {a}_history where legacy_model=?',(main(owner),)).fetchall()
assert ev['authority']=='user_direct_correction' and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
assert ev['exact_scope_routing']=={f'et11:membership:{n}':main(g) for g,(_,n,_) in expected.items()}
ec={}
for ref,(line,forms,formation) in entries.items():
 z=lex[line];assert z['line']==line and z['word']==ref and len(z['senses'])==1
 if formation:assert formation in z['etymology_text']
 key=ref+'\t'+z['pos'];e,h=census(fam,key)
 assert e['source_articles']==1 and len(e['slots'])==1,(ref,e['source_articles'],e['supplementary_slots'],len(e['slots']))
 alt,alth=get('stage643_v158_alternate_source_census','id=?',(e['v158_alternate_source_census_key'],));assert alt['reference']==key
 slot,=e['slots'];zn,=z['senses'];assert slot['source']==[Lh,line,0,z['sha_without_newline'],zn['id']] and slot['glosses']==zn['glosses']
 for u in e['supplementary_slots']:
  assert u['glosses']==zn['glosses'] and u['status']=='supplemental_source_only' and not u['holds'] and any(u['source']==rr['source'] for aa in alt['source_articles'] for rr in aa['slots'])
 for art in alt['source_articles']:
  assert art['word']==ref and art['pos']==z['pos'] and art['exact_text_grammar_equivalent_primary_articles']==[[Lh,line]]
  assert [zz['glosses'] for zz in art['slots']]==[zn['glosses']]
 held=slot.get('holds',[])+slot.get('v156_exact_prior_holds',[])
 for h0 in held:
  gr,grh=get(h0['table'],'model=? AND reference=? AND reading=?',(h0['model'],key,h0['key']))
  assert grh==h0['sha256']
 if ref in ('opponency','opposeless','opposer'):
  assert slot['status']=='prior_exact_scope_hold' and held and all(k['model']==main(owner) for k in held)
 else:
  assert slot['status']=='documented_formation_admission_separate' and slot['model']==main(children[0]) and not held
 ec[ref]=dict(v181_census_sha256=h,alternate_edition_sha256=alth,exact_slot=slot,all_prior_held_decisions=held,native_formation=z['etymology_text'],**numeric(forms))
rows=[];holds=[]
for lane in ('stage643_model_rank','stage643_working_rank'):
 ro,qo=map(json.loads,ev['original_rank'][lane]);olds=qo['recorded_competitors']
 assert [z[1] for z in olds]==['nonopposition','nonopposition\tnoun','opponency\tnoun','opposeless\tadj','opposer\tnoun','oppositionist\tnoun'] and all(z[0]=='external' for z in olds)
 assert not ro['open_internal_competitors'] and not ro['open_prior_competitors']
 archive={};src={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  t='stage643_'+k+'_disposition';a0,a0h=rank(t,main(owner));assert a0['recorded_competitors']==olds;archive[t]=a0h
  if k=='original_cap_model':src={x['candidate']:x['nonpoint_sources'] for x in a0['external_blocker_source_intervals']}
 active={}
 for g,(wd,n,lrefs) in expected.items():
  m=main(g);p,ph=rank(K,m);r,rh=rank(lane,m);cash=p['recorded_competitors'];q,=r['documented_candidates']
  assert [z[1] for z in cash]==lrefs and q['word']==wd and q['lexeme']==p['documented_representative']==f'et11:lexeme:{n}'
  assert not r['open_internal_competitors'] and not r['open_prior_competitors'] and not c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(lane,m)).fetchall()
  assert [z[0] for z in r['open_external_competitors']]==[x[1] for x in cash]
  assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck']
  rr,=c.execute('select b.model_id,m.lexeme_id,m.sense_id from binding b join membership m on b.membership_id=m.id where m.id=?',(f'et11:membership:{n}',))
  assert rr==(m,q['lexeme'],f'et11:sense:{n}')
  active[g]=(p,ph,r,rh,cash,q)
 assert sorted(z for v in active.values() for z in v[-2])==sorted(olds)
 for g in (owner,children[0]):
  p,ph,r,rh,cash,q=active[g]; floor=q['F'][0];assert q['typed_frequency'] and p['representative_F_lower']==floor
  cs={}
  for x in olds:
   ref=x[1];head=ref.split('\t',1)[0];numeric0=ec[head];a0=src[ref];assert set(a0)==set(lock)
   e0={**numeric0,'edge':x,'archived_source_caps':a0}
   if '\t' not in ref:
    assert ref=='nonopposition' and x in active[owner][-2]
    del e0['exact_slot']; e0['bare_no_identity_transfer_only_independent_whole_scope_upper']=True
   # Preserve any lower existing audited original cap; all application remains rank-only.
   if x[3]<e0['F_max']:e0['new_conservative_alternate_F_max']=e0['F_max'];e0['F_max']=x[3];e0['preserved_numerically_stronger_archived_effective_bound']=True
   cs[ref]=e0
  if g==children[0]:
   for key in ('opposeless\tadj','opposer\tnoun'):
    d=cs[key]; e=d['exact_slot']; c0=e['conditional_formation'];
    assert c0['model']==main(owner) and c0['semantic_identity_and_admission_open'] and c0['anchors'][0]['scope']=='et11:membership:9140' and d['all_prior_held_decisions']
    assert d['native_formation'].splitlines()[-1] in ('From oppose + -less.','From oppose + -er.')
    d.update(preserved_V67_rank_only_distinct_literal_terminal_branch=True,F_upper_if_unresolved_shared_model=d.pop('F_max'))
  cap=max(d['F_max'] for d in cs.values() if 'F_max' in d)
  ap=dict(rank_table=lane,model=main(g),winner=q['lexeme'],F=q['F'],F_lower=floor,live_q_sha256=ph,live_rank_sha256=rh,maximum_possible_F=cap,
     archived=archive,archived_full_comparator_roster=olds,previous_exact_live_edges=cash,owner_event_sha256=eh,
     live_group_hashes={main(k):{'pool_sha256':z[1],'rank_sha256':z[3]} for k,z in active.items()},source_proofs=cs,
     recorded_only=True,coverage_complete=False,global_certified=False)
  (rows if cap<floor else holds).append(ap)
print(json.dumps(dict(rows=rows,holds=holds,source_hashes={p.name:H(p.read_bytes()) for p in (L,BA,M,U,HB,HW,HS16,HS18,*data)},unresolved_UK_component_provenance=comph,no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
