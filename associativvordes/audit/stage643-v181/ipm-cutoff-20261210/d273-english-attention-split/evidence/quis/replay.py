"""Conservative D270 -> recorded-only STRUCT and SOLU result checks; no db writes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,BA,*data=map(Path,sys.argv[1:]);assert len(data)==3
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
 'acquirability':(73049,['acquirability','acquirabilities'],'From acquire + -ability.'),
 'acquirable':(73050,['acquirable','acquirables'],'From acquire + -able.'),
 'acquiry':(79007,['acquiry','acquiries'],'From acquire + -y.'),
 'unacquire':(735892,['unacquire','unacquires','unacquired','unacquiring'],'From un- + acquire.'),
 'acquisitional':(225253,['acquisitional'],'From acquisition + -al.'),
 'reacquisition':(276042,['reacquisition','reacquisitions'],'From re- + acquisition.'),
 'inquiree':(1470810,['inquiree','inquirees','enquiree','enquirees'],'inquire + -ee'),
 'inquirist':(1043285,['inquirist','inquirists','enquirist','enquirists'],'From inquire + -ist.'),
 'inquisitional':(213824,['inquisitional'],'From inquisition + -al.'),
 'inquisitee':(736801,['inquisitee','inquisitees'],'From inquisitor + -ee.'),
 'inquisitively':(98701,['inquisitively'],'From inquisitive + -ly.'),
 'inquirer':(158188,[],'From inquire + -er.')}
fam='quis'; main=lambda z:model(fam,z)
AF='prefix:addition:ad'; IF='prefix:direction:in'
CURRENT={AF:['acquirability\tnoun','acquirable\tadj','acquiry\tnoun','unacquire','unacquire\tverb'],
 IF:['inquiree','inquiree\tnoun','inquirer\tnoun','inquirist','inquirist\tnoun','inquisitional\tadj'],
 'latin-pivot:acquisitio':['acquisitional\tadj','reacquisition\tnoun'],
 'latin-pivot:inquisitio':[],
 'latin-pivot:inquisitivus':['inquisitively\tadv'],
 'latin-pivot:inquisitor':['inquisitee\tnoun']}
ARCH={AF:['acquirability\tnoun','acquirable\tadj','acquiry\tnoun','acquisitional\tadj','reacquisition\tnoun','unacquire','unacquire\tverb'],
 IF:['inquiree','inquiree\tnoun','inquirer\tnoun','inquirist','inquirist\tnoun','inquisitee\tnoun','inquisitional\tadj','inquisitively\tadv']}
EV={AF:{126:{9701:AF,9702:'latin-pivot:acquisitio',9713:AF}},
 IF:{126:{9703:IF,9704:IF,9710:IF,9711:'latin-pivot:inquisitio',9712:IF},
     149:{9703:IF,9704:IF,9710:'latin-pivot:inquisitivus',9712:'latin-pivot:inquisitor'}}}
LIVEIDS={AF:[9701,9713],'latin-pivot:acquisitio':[9702],IF:[9703,9704],'latin-pivot:inquisitio':[9711],'latin-pivot:inquisitivus':[9710],'latin-pivot:inquisitor':[9712]}
WIN={AF:9701,IF:9704,'latin-pivot:acquisitio':9702,'latin-pivot:inquisitio':9711,'latin-pivot:inquisitivus':9710,'latin-pivot:inquisitor':9712}
LEX=lambda n:f'et11:lexeme:{n}'
SCOPE=lambda n:f'et11:membership:{n}'
NUM={k:numeric(forms) for k,(i,forms,_) in entries.items() if forms}
POSMAP={}
for k,(i,forms,et) in entries.items():
 q=lex[i];assert q['word']==k and q['etymology_text'].endswith(et) and len(q['senses'])==1
 ce,ch=census(fam,k+'\t'+q['pos'])
 v,vh=get('stage643_v158_alternate_source_census','id=?',(ce['v158_alternate_source_census_key'],));assert v['reference']==ce['reference']
 ns,=q['senses']; a,=ce['slots'];assert a['status']=='documented_formation_admission_separate' and not a['holds']
 assert a['source']==[Lh,i,0,q['sha_without_newline'],ns['id']] and a['glosses']==ns['glosses'] and ce['source_articles']==1 and not ce['supplementary_slots']
 for u in v['source_articles']:
  assert u['word']==k and u['pos']==q['pos'] and u['exact_text_grammar_equivalent_primary_articles']==[[Lh,i]] and [z['glosses'] for z in u['slots']]==[ns['glosses']]
 context={}
 if k=='inquiree':
  ea=lex[1470811];u,=ea['senses'];assert ea['word']=='enquiree' and ea['pos']==q['pos'] and u['alt_of']==[{'word':'inquiree'}]
  context={'frozen_alternate_included':[1470811,ea['sha_without_newline'],u]}
 if k=='inquisitional':
  assert a['model']==main(IF) and et=='From inquisition + -al.'
  context={'preserve_existing_owner_rank_and_charge_natively_to_any_possible_route':True,'archive_descriptor_first_in_not_new_anchor':True}
 POSMAP[k]=dict(v181_census_sha256=ch,verbatim_formation=q['etymology_text'],exact_slot_census=a,alternate_edition_sha256=vh,**context)
rows=[];holds=[]
for prefix, group in [(AF,[AF,'latin-pivot:acquisitio']),(IF,[IF,'latin-pivot:inquisitio','latin-pivot:inquisitivus','latin-pivot:inquisitor'])]:
 old=main(prefix)
 for lane in ('stage643_model_rank','stage643_working_rank'):
  revisions=[]; src={}
  assert sorted(x[0] for x in c.execute(f'select revision from {O}_history where legacy_model=?',(old,)))==list(EV[prefix])
  for rev,route in EV[prefix].items():
   h,hh=get(O+'_history','legacy_model=? AND revision=?',(old,rev))
   assert h['authority']=='user_direct_correction' and h['no_historical_membership_or_frequency_mutation'] and not h['comparator_arrays_copied_to_children']
   assert h['exact_scope_routing']=={SCOPE(n):main(z) for n,z in route.items()}
   rr,qq=map(json.loads,h['original_rank'][lane]);a=qq['recorded_competitors']
   assert [z[1] for z in a]==ARCH[prefix] and all(z[0]=='external' for z in a) and not rr['open_internal_competitors'] and not rr['open_prior_competitors']
   revisions.append(dict(revision=rev,owner_event_sha256=hh,archived_edges=a))
  ashes={}
  pr,prh=rank('stage643_v23_exact_protected_rank_scope_pruning',old)
  retired=pr['exact_removed_edges']
  assert pr['original_hold_and_correct_model_untouched'] and len(retired)==3 and all(z[0]=='internal' and z[2:]==[100,100] for z in retired)
  assert sorted(z[1] for z in retired)==sorted(z['scope'] for z in pr['proof']) and all(z['correct_historical_model']==main('latin-pivot:quaestio') and not c.execute('SELECT * FROM binding WHERE membership_id=?',(z['scope'],)).fetchall() for z in pr['proof'])
  for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   t='stage643_'+k+'_disposition';a0,a0h=rank(t,old); assert a0['recorded_competitors']==a+retired,(t,old,lane,a0['recorded_competitors'],a+retired);ashes[t]=a0h
   if k=='original_cap_model':src={x['candidate']:x['nonpoint_sources'] for x in a0['external_blocker_source_intervals']}
  active={}
  for g in group:
   m=main(g);p,ph=rank(K,m);r,rh=rank(lane,m);cash=p['recorded_competitors']
   assert [z[1] for z in cash]==CURRENT[g]
   assert not r['open_internal_competitors'] and not r['open_prior_competitors'] and not c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(lane,m)).fetchall()
   assert [z[0] for z in r['open_external_competitors']]==[x[1] for x in cash]
   assert sorted(LEX(i) for i in LIVEIDS[g])==sorted(x['lexeme'] for x in r['documented_candidates'])
   for i in LIVEIDS[g]:
    rr,=c.execute('select b.model_id,m.lexeme_id,m.sense_id from binding b join membership m on b.membership_id=m.id where m.id=?',(SCOPE(i),))
    assert rr==(m,LEX(i),f'et11:sense:{i}')
   assert p['status']=='coverage_recheck_required' and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck']
   active[g]=(p,ph,r,rh,cash)
  assert sorted(z for v in active.values() for z in v[-1])==sorted(a)
  for g in group:
   m=main(g);p,ph,r,rh,cash=active[g]
   q,=[x for x in r['documented_candidates'] if x['lexeme']==LEX(WIN[g])]
   assert q['typed_frequency'] and q['lexeme']==p['documented_representative'];floor=q['F'][0];assert floor==p['representative_F_lower']
   cap={};maxs=0.0
   for x in a:
    ref=x[1];head=ref.split('\t',1)[0]; scope=POSMAP[head];
    if '\t' not in ref:assert x in active[prefix][-1] and head in NUM
    alias_proof=scope if '\t' in ref else {'bare_untouched_no_typed_substitution':True}
    ev=dict(edge=x,archived_source_caps=src.get(ref),**alias_proof)
    if x[3]<floor or head not in NUM:
     ev.update(F_max=x[3],preserved_original_effective_bound=True)
    else:
     ev.update(NUM[head])
     if ev['F_max']>=floor and '\t' in ref and head!='inquisitional':
      ex=scope['exact_slot_census']; src_model=ex['model']
      # Restrict terminal contrast to exact independently documented acquisition vs acquire or
      # inquisitor vs inquisitive; no inference for unsuffixed inherited or spelling-only rows.
      routes={'acquisitional','reacquisition','acquirability','acquirable','acquiry','unacquire','inquisitee','inquisitively'}
      if head in routes and src_model!=m and any(src_model==main(k) and x in active[k][-1] for k in group):
       ev.update(different_owner_terminal_route_preserved=True,counterfactual_F_if_admitted=ev.pop('F_max'))
    if 'F_max' in ev:maxs=max(maxs,ev['F_max'])
    cap[ref]=ev
   maxs=max([maxs]+[v['F'][1] for v in r['documented_candidates'] if v!=q])
   out=dict(rank_table=lane,model=m,winner=q['lexeme'],F=q['F'],F_lower=floor,live_q_sha256=ph,live_rank_sha256=rh,maximum_possible_F=maxs,
    archived=ashes,archived_full_comparator_roster=a+retired,prior_protected_archive_pruning={'edges':retired,'unchanged_proof_sha256':prh,'original_exact_proof':pr['proof']},previous_exact_live_edges=cash,owner_events=revisions,
    live_group_hashes={main(k):{'pool_sha256':z[1],'rank_sha256':z[3]} for k,z in active.items()},source_proofs=cap,
    recorded_only=True,coverage_complete=False,global_certified=False)
   ((rows if maxs<floor else holds)).append(out)
print(json.dumps(dict(rows=rows,holds=holds,source_hashes={p.name:H(p.read_bytes()) for p in (L,BA,*data)},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
