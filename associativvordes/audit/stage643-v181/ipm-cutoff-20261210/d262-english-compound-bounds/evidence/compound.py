"""Reproduce the two exact current/archived recorded-scope tests without DB writes."""
import hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,BA=map(Path,sys.argv[1:])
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
b,w=J(Bp),J(Wp)
assert b['rows']==13183627 and w['rows']==10938989 and w['mass']==2128165157
opts=[
 ('reg:en:latin-pivot:rectangulus','birectangular',9944,'rectangular',265843,
 [['external','birectangular\tadj',100,66.66666666666667]],
 'bi-rectangular', 'https://link.springer.com/article/10.1007/s10699-008-9147-6'),
 ('ven:en:prefix:around:circum','circumventive',992,'circumvent',160540,
 [['external','circumvention\tnoun',1.597929860466704,1.597929860466704],['external','circumventive\tadj',100,66.66666666666667]],
 'circum-ventive','https://nationalaglawcenter.org/wp-content/uploads/assets/bibarticles/lawrence_created.pdf#page=37')]
lex={x['word']:x for x in J(L) if x['word'] in [s[1] for s in opts]};R=[];holds=[]
for mdl,word,id,winner,idx,old,variant,url in opts:
 m='stage643:model:'+mdl; fam='et11:family:'+mdl.split(':')[0]; ref=word+'\tadj'; v=lex[word]
 assert v['line']==idx and v['pos']=='adj' and len(v['senses'])==1 and not (v['senses'][0]['alt_of'] or v['senses'][0]['form_of'])
 a,ah=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?",(fam,ref)); s,=a['slots']
 assert not a['supplementary_slots'] and a['source_articles']==1 and s['glosses']==v['senses'][0]['glosses'] and s['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',idx,0,v['sha_without_newline'],v['senses'][0]['id']]
 assert all(u['form'].split() in (['more',word],['most',word]) for u in v['forms'] or [])
 key=a['v158_alternate_source_census_key']; alt,g=get('stage643_v158_alternate_source_census','id=?',(key,))
 holds0=[]
 for rr in (s.get('v156_exact_prior_holds',[])+s.get('holds',[])):
  row,hh=get(rr['table'],'model=? AND reference=? AND reading=?',(m,ref,rr['key']));assert hh==rr['sha256'];holds0.append(hh)
 if word=='circumventive':
  assert a['v181_whole_typed_model'] is None and s['status']=='prior_exact_scope_hold' and holds0
 else: assert a['v181_whole_typed_model']==m and s['status']=='documented_formation_admission_separate'
 i,j=b['targets'][word],w['targets'][word]
 assert [z[:2] for z in i['joins']]==[z[:2] for z in j['joins']]==[[word[:q],word[q:]] for q in range(1,len(word))]
 for _,_,u,bins in i['joins']:assert u==sum(min(x,y) for _,x,y in bins)
 # Published / historical exact head within the broad orthography selector; also count all primary plausible single splits.
 Bn=sum(i['joined'].values())+sum(t[2] for t in i['joins'])
 Wn=sum(t[2] for t in j['joined_raw'])+sum(t[2] for t in j['joined_approved'])+sum(min(p+q,r+s) for _,_,p,r,q,s in j['joins'])
 seen=[(key,x) for row in J(BA).values() for key,x in row.items() if word in norm(key)]
 Bcap=up(Bn,95796123)+sum(x for _,x in seen);Wcap=up(Wn,1774340186)
 # No positive lexical IPM, no literal absence-to-zero inference: require measurable positive physical mass in both source upper envelopes.
 assert Bcap>=0 and Wcap>=0
 ext=(math.log1p(Bcap)+math.log1p(Wcap))*100/(3*math.log(301))
 for t in ('stage643_model_rank','stage643_working_rank'):
  p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));r,rh=get(t,'model=?',(m,))
  assert p['status']=='recorded_competitor_not_strictly_bounded' and p['recorded_competitors']==old and not p['coverage_complete'] and not p['global_certified'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
  cand={x['lexeme']:x for x in r['documented_candidates']}; rep=cand[f'et11:lexeme:{id}'];lo=rep['F'][0]
  assert rep['typed_frequency'] and rep['word']==winner and p['documented_representative']==f'et11:lexeme:{id}' and p['representative_F_lower']==lo
  others={k:v['F'][1] for k,v in cand.items() if v is not rep};maxi=max([0,*others.values()]);assert maxi<lo
  archived={};original=None
  for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
   tab='stage643_'+k+'_disposition'
   av,hh=get(tab,'rank_table=? AND model=?',(t,m));assert av['recorded_competitors']==old;archived[tab]=hh
   if k=='original_cap_model':se,=av['external_blocker_source_intervals'];assert se['candidate']==ref;original=se['nonpoint_sources']
  assert original[B]==original[W]==[0,None] and all(x==[0,0.] for k,x in original.items() if 'hermit_' in k)
  others_external={x[1]:x[-1] for x in old if x[1]!=ref};assert max([0,*others_external.values()])<lo
  d=dict(model=m,rank_table=t,winner=rep['lexeme'],F=rep['F'],F_lower=lo,maximum_possible_F=max([maxi,ext,*others_external.values()]),
   external_ceiling_F=ext,older_recorded_roster=old,prior_source_IPM=original,proposed_rank_only_source_envelopes={B:[0,Bcap],W:[0,Wcap]},
   archived=archived,live_q_sha256=ph,live_rank_sha256=rh,gloss=s['glosses'],source=s['source'],census_sha256=ah,v158_census_sha256=g,
   authentic_hyphen_path=variant,attestation=url,held_scope_hashes=holds0,no_admission_change=True,
   already_bounded_internal=others,already_bounded_external=others_external,approved_bnc_joined=seen,no_lexical_zero_assignment=True,
   physical_upper_token_counts={B:Bn,W:Wn},literal_original_IPM_not_asserted=True,recorded_only=True,coverage_complete=False,global_certified=False)
  if Bcap>0 and Wcap>0 and d['maximum_possible_F']<lo:R.append(d)
  else:holds.append(d)
print(json.dumps(dict(rows=R,holds=holds,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,BA)},no_database_writes=True),sort_keys=True,ensure_ascii=False,indent=2))
