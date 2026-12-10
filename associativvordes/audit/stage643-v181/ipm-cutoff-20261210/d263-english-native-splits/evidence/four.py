"""Reproduce four exact current/archived recorded-scope tests without DB writes."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,B2,W2,BS,BL,BA=map(Path,sys.argv[1:])
c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(p.read_bytes())
def get(t,x,args):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',args);return json.loads(s),H(s.encode())
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
Bh='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';Wh='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert H(BA.read_bytes())==Bh and dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:Bh,W:Wh}
b,w,b2,w2,bs=map(J,(Bp,Wp,B2,W2,BS))
assert all(x['rows']==13183627 for x in (b,b2,bs)) and all((x['rows'],x['mass'])==(10938989,2128165157) for x in (w,w2))
for x,y in ((b,b2),(w,w2)):
 assert not (set(x['targets']) & set(y['targets'])); x['targets'].update(y['targets'])
assert H(BL.read_bytes())=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(BL,'rt')); ba=[(key,x) for row in J(BA).values() for key,x in row.items()]

opts=[
 ('anim:en:latin-pivot:animosus','animose','adj',1782,'animosity',183417,66.66666666666667,66.66666666666667,
  ['animose','animous','animos'],'animous', 'https://www.gutenberg.org/cache/epub/673/pg673-images.html'),
 ('exist:en:prefix:together:co','coexister','noun',3976,'coexist',378495,100,66.66666666666667,
  ['coexister','coexisters'],'co-exister; co-existers','https://pubmed.ncbi.nlm.nih.gov/39088382/'),
 ('strig:en:latin-pivot:strictura','stricturing','adj',11227,'stricture',771295,66.6763453898193,66.6763453898193,
  ['stricturing','strictureing'],'strictureing','https://fg.bmj.com/content/flgastro/6/3/178.full.pdf#page=2'),
 ('fac:en:latin-pivot:orificium','orificial','adj',1142,'orifice',528867,100,66.66666666666667,
  ['orificial'],'ori-ficial; orifi-cial','https://pmc.ncbi.nlm.nih.gov/articles/PMC9155807/')]
lex={x['word']:x for x in J(L) if x['word'] in [s[1] for s in opts]};R=[];holds=[]
for mdl,word,pos,id,winner,idx,cap_before,old_cap,aliases,variant,url in opts:
 old=[['external',word+'\t'+pos,cap_before,old_cap]]
 old_archive=old+([['internal','et11:membership:3975',7.931235946441422,7.931235946441422]] if word=='coexister' else [])
 m='stage643:model:'+mdl; fam='et11:family:'+mdl.split(':')[0]; ref=word+'\t'+pos; v=lex[word]
 assert v['line']==idx and v['pos']==pos and len(v['senses'])==1 and not (v['senses'][0]['alt_of'] or v['senses'][0]['form_of'])
 a,ah=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",(fam,ref)); s,=a['slots']
 assert a['source_articles']==1 and s['glosses']==v['senses'][0]['glosses'] and s['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',idx,0,v['sha_without_newline'],v['senses'][0]['id']]
 if word=='animose':
  su,=a['supplementary_slots'];assert su['glosses']==s['glosses'] and su['status']=='supplemental_source_only' and not(su['alt_of'] or su['form_of'])
  vv,=[z for z in J(L) if z['word']=='animous']; vs,=vv['senses']
  assert {x['form'] for x in v['forms']}=={'more animose','most animose','animous'} and vs['alt_of']==[{'word':'animose'}] and 'Middle English animos' in v['etymology_text']
 else: assert not a['supplementary_slots']
 if word=='coexister': assert {x['form'] for x in v['forms']}=={'coexisters'}
 if word in ('orificial','stricturing'): assert not v['forms']
 key=a['v158_alternate_source_census_key']; alt,g=get('stage643_v158_alternate_source_census','id=?',(key,))
 holds0=[]
 for rr in (s.get('v156_exact_prior_holds',[])+s.get('holds',[])):
  row,hh=get(rr['table'],'model=? AND reference=? AND reading=?',(m,ref,rr['key']));assert hh==rr['sha256'];holds0.append(hh)
 if word=='stricturing':
  assert a['v181_whole_typed_model'] is None and s['status']=='prior_exact_scope_hold' and holds0
 else: assert a['v181_whole_typed_model']==m and s['status']=='documented_formation_admission_separate'
 Bn=Wn=0; rawweb={}; appliedweb={};rawbnc={}; cuts={}
 for alias in aliases:
  i,j=b['targets'][alias],w['targets'][alias]
  assert [z[:2] for z in i['joins']]==[z[:2] for z in j['joins']]==[[alias[:q],alias[q:]] for q in range(1,len(alias))]
  for _,_,u,bins in i['joins']:assert u==sum(min(x,y) for _,x,y in bins)
  # Animous/animos are documented full-headed forms, not substring aliases for e.g. unanimous/animosity.
  # Preserve locked lookup-map inputs even when the surface spelling differs.
  def in_scope(key):return word!='animose' or norm(key)==alias
  for key,mass in i['joined'].items():
   if in_scope(key) or norm(look.get(key,key))==alias:
    assert key not in rawbnc or rawbnc[key]==mass;rawbnc[key]=mass
  for z in j['joined_raw']:
   if in_scope(z[1]):
    assert z[0] not in rawweb or rawweb[z[0]]==z;rawweb[z[0]]=z
  for z in j['joined_approved']:
   if in_scope(z[1]):
    assert z[0] not in appliedweb or appliedweb[z[0]]==z;appliedweb[z[0]]=z
  p=sum(t[2] for t in i['joins']);q=sum(min(a+b,c+d) for _,_,a,c,b,d in j['joins']); Bn+=p; Wn+=q;cuts[alias]=[p,q]
 if word=='orificial':
  # Strictly overinclusive positive physical token mass, not a normative point:
  # charge the entire orthographic stem incl. unrelated calorific/honorific family tokens.
  for key,mass in bs['targets']['orific']['joined'].items():
   assert key not in rawbnc or rawbnc[key]==mass;rawbnc[key]=mass
 Bn+=sum(rawbnc.values());Wn+=sum(t[2] for t in rawweb.values())+sum(t[2] for t in appliedweb.values())
 seen=[(key,x) for key,x in ba if any(norm(key)==y if word=='animose' else y in norm(key) for y in aliases)]
 Bcap=up(Bn,95796123)+sum(x for _,x in seen);Wcap=up(Wn,1774340186)
 assert Bcap>=0 and Wcap>=0
 for t in ('stage643_model_rank','stage643_working_rank'):
  p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));r,rh=get(t,'model=?',(m,))
  assert p['status']=='recorded_competitor_not_strictly_bounded' and p['recorded_competitors']==old and not p['coverage_complete'] and not p['global_certified'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
  cand={x['lexeme']:x for x in r['documented_candidates']}; rep=cand[f'et11:lexeme:{id}'];lo=rep['F'][0]
  assert rep['typed_frequency'] and rep['word']==winner and p['documented_representative']==f'et11:lexeme:{id}' and p['representative_F_lower']==lo
  others={k:v['F'][1] for k,v in cand.items() if v is not rep};maxi=max([0,*others.values()]);assert maxi<lo
  archived={};original=None
  for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   tab='stage643_'+k+'_disposition'
   av,hh=get(tab,'rank_table=? AND model=?',(t,m));assert av['recorded_competitors']==old_archive;archived[tab]=hh
   if k=='original_cap_model':se,=av['external_blocker_source_intervals'];assert se['candidate']==ref;original=se['nonpoint_sources']
  subs=[x[1] for k,x in original.items() if 'hermit_' in k]
  assert original[B]==original[W]==[0,None] and subs==([.00187,.001447] if word=='stricturing' else [0.,0.])
  ext=(math.log1p(Bcap)+math.log1p(Wcap)+math.log1p(sum(subs)/2))*100/(3*math.log(301))
  if word=='coexister':
   zz,zha=get('stage643_v11_exact_scope_rank_pruning','rank_table=? AND model=? AND scope=?',(t,m,'et11:membership:3975'))
   assert zz['previous_exact_edge']==old_archive[1]
   others['et11:membership:3975']=zz['previous_exact_edge'][-1]
   maxi=max(maxi,others['et11:membership:3975']);archived['stage643_v11_exact_scope_rank_pruning']=zha
  others_external={x[1]:x[-1] for x in old if x[1]!=ref};assert max([0,*others_external.values()])<lo
  d=dict(model=m,rank_table=t,winner=rep['lexeme'],F=rep['F'],F_lower=lo,maximum_possible_F=max([maxi,ext,*others_external.values()]),
   external_ceiling_F=ext,older_recorded_roster=old_archive,live_recorded_competitors=old,prior_source_IPM=original,proposed_rank_only_source_envelopes={B:[0,Bcap],W:[0,Wcap]},
   archived=archived,live_q_sha256=ph,live_rank_sha256=rh,gloss=s['glosses'],source=s['source'],census_sha256=ah,v158_census_sha256=g,
   authentic_hyphen_path=variant,attestation=url,held_scope_hashes=holds0,no_admission_change=True,
   already_bounded_internal=others,already_bounded_external=others_external,approved_bnc_joined=seen,no_lexical_zero_assignment=True,
   physical_upper_token_counts={B:Bn,W:Wn},all_single_splits=cuts,aliases=aliases,literal_original_IPM_not_asserted=True,recorded_only=True,coverage_complete=False,global_certified=False)
  if Bcap>0 and Wcap>0 and d['maximum_possible_F']<lo:R.append(d)
  else:holds.append(d)
print(json.dumps(dict(rows=R,holds=holds,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,B2,W2,BS,BL,BA)},no_database_writes=True),sort_keys=True,ensure_ascii=False,indent=2))
