"""Verify strict recorded English FORM comparisons from D269; no database mutations."""
import hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,BA,*data=map(Path,sys.argv[1:]);assert len(data)==6
c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(p.read_bytes())
def get(t,x,a):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',a);return json.loads(s),H(s.encode())
def rank(t,m):
 return get(t,'rank_table=? AND model=?',(lane,m)) if t!=lane else get(t,'model=?',(m,))
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
Bh='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';Wh='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
Lh='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert H(BA.read_bytes())==Bh and dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:Bh,W:Wh}
b={};w={}
for n,p in enumerate(data):
 x=J(p);kind='bnc' if n%2==0 else 'uk'; assert x['mode']==kind
 assert x['rows']==(13183627 if n%2==0 else 10938989)
 if n%2:assert x['mass']==2128165157
 y=w if n%2 else b; assert not (set(y)&set(x['targets'])); y.update(x['targets'])
ba=[(key,x) for row in J(BA).values() for key,x in row.items()]
lex={x['line']:x for x in J(L)}
model=lambda suffix:'stage643:model:form:en:'+suffix
CEN='stage643_v181_reconciled_census'
K='stage643_current_recorded_pool'
opts=[('prefix:across:trans','latin-pivot:transformatio',126,4406,4412,'transformation',46.60366849518816,
       {'agrotransformation':586214,'intertransformation':1303099,'phototransformation':257500,'phytotransformation':255373},
       ['agrotransformation','agrotransformation\tnoun','intertransformation','intertransformation\tnoun','phototransformation\tnoun','phytotransformation\tnoun','transformability\tnoun','transformable\tadj','transformer\tnoun','transformism\tnoun','transformist\tadj','transformist\tnoun']),
      ('prefix:direction:in','native-suffix:adjectival:-ative',159,4408,4410,'informative',30.928465353100403,
       {'informativeness':213309},['informant\tnoun','informativeness\tnoun','informed\tadj'])]
def census(ref):
 q,h=get(CEN,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:form' AND json_extract(payload,'$.reference')=?",(ref,))
 return q,h
def numeric(word):
 forms=[word,word+('es' if word.endswith('ness') else 's')]
 rawB={};rawW={};apW={};bn=wn=0; cuts={}
 for f in forms:
  i,j=b[f],w[f]
  assert [z[:2] for z in i['joins']]==[z[:2] for z in j['joins']]==[[f[:k],f[k:]] for k in range(1,len(f))]
  for _,_,u,zz in i['joins']:assert u==sum(min(x,y) for _,x,y in zz)
  for a,v in i['joined'].items():assert a not in rawB or rawB[a]==v;rawB[a]=v
  for zz in j['joined_raw']:assert zz[0] not in rawW or rawW[zz[0]]==zz;rawW[zz[0]]=zz
  for zz in j['joined_approved']:assert zz[0] not in apW or apW[zz[0]]==zz;apW[zz[0]]=zz
  lo=sum(z[2] for z in i['joins']);hi=sum(min(g+e,k+f0) for _,_,g,k,e,f0 in j['joins']);cuts[f]=[lo,hi];bn+=lo;wn+=hi
 bn+=sum(rawB.values());wn+=sum(z[2] for z in rawW.values())+sum(z[2] for z in apW.values())
 oldBa=[(k,v) for k,v in ba if any(f in norm(k) for f in forms)]
 bc=up(bn,95796123)+sum(x[1] for x in oldBa);wc=up(wn,1774340186)
 assert bc>0 and wc>0
 return dict(all_aliases_charged=forms,physical_bound_counts={B:bn,W:wn},native_bounds={B:[0,bc],W:[0,wc]},all_cuts=cuts,F_max=(math.log1p(bc)+math.log1p(wc))*100/(3*math.log(301)),
             approved_bnc_padding=oldBa,matched_uk_raw_rows=list(rawW.values()),raw_BNC_joined=rawB,historical_subtitle_point_not_claimed=True)
rows=[]
for old,new,rev,pid,cid,word,floor,sites,allrefs in opts:
 main,target=model(old),model(new); clone=lambda n:f'et11:membership:{n}'
 ev,eh=get('stage643_owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(main,rev))
 assert ev['authority']=='user_direct_correction' and ev['no_historical_membership_or_frequency_mutation'] and not ev['comparator_arrays_copied_to_children']
 assert not ev['predecessor_owner_events'] and ev['exact_scope_routing']=={clone(pid):main,clone(cid):target}
 routed={}
 for n,k in [(pid,main),(cid,target)]:
  rr,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where m.id=?',(clone(n),))
  assert rr[:4]==(clone(n),f'et11:lexeme:{n}',f'et11:sense:{n}',k);routed[clone(n)]=rr
 evidence={}; contrasts={}
 for ref in allrefs:
  head=ref.split('\t')[0]
  if '\t' not in ref:
   # Bare archived edges are not alias-admitted: charge same all-POS physical bound independently.
   assert head in sites; continue
  ce,ch=census(ref)
  if head not in sites:
   ss=[x for x in ce['slots'] if x['status']!='nonindependent_or_gloss_missing']
   extra={}
   if ref=='informed\tadj':
    assert ce['source_articles']==2 and not ce['supplementary_slots'] and len(ss)==5 and all(not z['holds'] for z in ss)
    assert [(z['status'],z.get('model')) for z in ss]==[('documented_formation_admission_separate',main)]*2+[('undecided',None)]*3
    for line,phrase in [(61066,'From inform + -ed.'),(61067,'From in- + formed;')]:
     nn=lex[line]; assert nn['word']==head and nn['pos']=='adj' and nn['etymology_text'].startswith(phrase)
     for idx,ns in enumerate(nn['senses']):
      src=[Lh,line,idx,nn['sha_without_newline'],ns['id']];q,=[s for s in ss if s['source']==src];assert q['glosses']==ns['glosses']
    extra={'not_same_terminal_ative_route_in_any_original_adjective_slot':True,'undecided_other_senses_preserved':True,'exact_source_routes':{line:lex[line]['etymology_text'] for line in (61066,61067)}}
   else:
    assert ss and all(z['status']=='documented_formation_admission_separate' and z['model']==main and not z['holds'] for z in ss)
    extra={'only_retained_parent_terminal_route':True}
   contrasts[ref]=dict(census_sha256=ch,slots=ce['slots'],**extra)
   continue
  nn=lex[sites[head]]
  assert ce['source_articles']==1 and not ce['supplementary_slots'] and len(ce['slots'])==len(nn['senses'])==1 and nn['word']==head and nn['pos']=='noun'
  v,vh=get('stage643_v158_alternate_source_census','id=?',(ce['v158_alternate_source_census_key'],));assert v['reference']==ref
  for aa in v['source_articles']:
   assert aa['word']==head and aa['pos']=='noun' and aa['exact_text_grammar_equivalent_primary_articles']==[[Lh,nn['line']]] and [u['glosses'] for u in aa['slots']]==[u['glosses'] for u in nn['senses']]
  sl,=ce['slots']; ns,=nn['senses']
  assert sl['source']==[Lh,nn['line'],0,nn['sha_without_newline'],ns['id']] and sl['glosses']==ns['glosses']
  if head=='phytotransformation':
   hh,=sl['holds']; assert sl['status']=='prior_exact_scope_hold' and hh['model']==main
   hhobj,hhh=get(hh['table'],'model=? AND reference=? AND reading=?',(main,ref,hh['key']));assert hhh==hh['sha256']
   guard={'existing_exact_hold':hh,'hold_preservation_only':True,'also_charged_worst_case_to_child_without_admission':True}
  else:
   assert sl['status']=='documented_formation_admission_separate' and sl['model']==target and not sl['holds']
   pf,=sl['proofs']; an,=pf['anchors'];assert an['scope']==clone(cid) and an['model']==target
   guard={'same_child_documentary_formation_only':True}
  if head.endswith('transformation'):assert 'transformation' in nn['etymology_text'].lower()
  else:assert 'informative + -ness' in nn['etymology_text'].lower()
  evidence[head]=dict(census_sha256=ch,supplementary_census_sha256=vh,exact_slot=sl,native_formation=nn['etymology_text'],**guard,**numeric(head))
  assert evidence[head]['F_max']<floor
 for lane in ('stage643_model_rank','stage643_working_rank'):
  origR,origQ=map(json.loads,ev['original_rank'][lane]);archive=origQ['recorded_competitors']
  assert [x[1] for x in archive]==allrefs and all(x[0]=='external' for x in archive)
  pp,pph=rank(K,main);p,ph=rank(K,target);r,rh=rank(lane,target);pr,prh=rank(lane,main)
  assert sorted(pp['recorded_competitors']+p['recorded_competitors'])==sorted(archive)
  assert not pr['open_internal_competitors'] and not pr['open_prior_competitors'] and not c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(lane,main)).fetchall()
  assert {x['lexeme'] for x in origR['documented_candidates']}=={f'et11:lexeme:{pid}',f'et11:lexeme:{cid}'}
  h={}
  for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   tab='stage643_'+k+'_disposition';a,ah=rank(tab,main);assert a['recorded_competitors']==archive;h[tab]=ah
   if k=='original_cap_model':se={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
  for x in archive:
   ref=x[1];head=ref.split('\t')[0]
   if head in sites:
    z=se[ref];assert z[B]==z[W]==[0,None] and set(z)==set((B,W))|{k for k in z if 'hermit_' in k} and len(z)==4 and all(z[k]==[0,0.] for k in z if 'hermit_' in k)
   else:assert ref in contrasts and x in pp['recorded_competitors']
  q,=r['documented_candidates']; assert q['lexeme']==p['documented_representative']==f'et11:lexeme:{cid}' and q['word']==word and q['typed_frequency'] and q['F'][0]==p['representative_F_lower']==floor
  assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
  assert [x[0] for x in r['open_external_competitors']]==[x[1] for x in p['recorded_competitors']]
  rows.append(dict(rank_table=lane,model=target,winner=q['lexeme'],F=q['F'],F_lower=floor,live_q_sha256=ph,live_rank_sha256=rh,
                   predecessor_q_sha256=pph,predecessor_rank_sha256=prh,owner_event_sha256=eh,
                   archived=h,archived_full_comparator_roster=archive,previous_exact_live_edges=p['recorded_competitors'],
                   source_proofs={x[1]:dict(edge=x,archived_source_caps=se[x[1]],**evidence[x[1].split('\t')[0]]) for x in archive if x[1].split('\t')[0] in evidence},
                   contrast_proofs=contrasts,maximum_possible_F=max(e['F_max'] for e in evidence.values()),
                   recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=rows,source_hashes={p.name:H(p.read_bytes()) for p in (L,BA,*data)},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
