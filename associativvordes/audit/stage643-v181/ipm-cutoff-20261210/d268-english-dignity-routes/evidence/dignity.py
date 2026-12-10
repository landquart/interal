"""Both exact DIGN English owner-child recorded competitions; read-only."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,BA=map(Path,sys.argv[1:]);c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def H(x):return hashlib.sha256(x).hexdigest()
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def get(t,x,a):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',a);return json.loads(s),H(s.encode())
def up(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
Bh='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f';Wh='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert H(BA.read_bytes())==Bh and dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:Bh,W:Wh}
b,w=J(Bp),J(Wp)
assert b['rows']==13183627 and w['rows']==10938989 and w['mass']==2128165157
stem='stage643:model:dign:en:'; main=stem+'prefix:negative:in'; a=stem+'latin-pivot:indignatio';d=stem+'latin-pivot:indignitas'
O='stage643_owner_postroot_batch_model_split'
events={k:get(O+'_history','legacy_model=? AND revision=?',(main,k)) for k in (126,147)}
assert c.execute(f'select revision from {O}_history where legacy_model=? order by revision',(main,)).fetchall()==[(126,),(147,)]
for p,h in events.values():assert p['authority']=='user_direct_correction' and p['no_historical_membership_or_frequency_mutation'] and not p['comparator_arrays_copied_to_children']
v,h=events[126]; vv,hh=events[147]
assert vv['predecessor_owner_events']==[{'event_sha256':h,'packet_sha256':v['packet_sha256'],'revision':126,'survives':True}]
ids=lambda n:f'et11:membership:{n}'
assert v['exact_scope_routing']=={ids(3769):a,ids(3770):main,ids(3772):main,ids(3773):main} and vv['exact_scope_routing']=={ids(3770):main,ids(3772):d,ids(3773):main}
for n,word,model in [(3769,'indignation',a),(3770,'indignant',main),(3772,'indignity',d),(3773,'indignantly',main)]:
 rr,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where m.id=?',(ids(n),))
 assert rr==(ids(n),f'et11:lexeme:{n}',f'et11:sense:{n}',model,word)
lex=J(L); sources={l:[x for x in lex if x['word']==l and x['lang_code']=='en'] for l in ['indign','indignatio','indignify']}
for k,line,pos,ss in [('indign',351386,'adj',3),('indignatio',429596,'noun',1),('indignify',523631,'verb',1)]:
 z,=sources[k]; assert z['line']==line and z['pos']==pos and len(z['senses'])==ss
 assert not c.execute("select 1 from stage643_v181_reconciled_census where json_extract(payload,'$.language')='en' and json_extract(payload,'$.family')='et11:family:dign' and json_extract(payload,'$.reference') like ?",(k+'\t%',)).fetchone()
assert sorted(x['glosses'][0] for x in sources['indign'][0]['senses'])==sorted(['Unworthy, undeserving.','disgraceful','unbecoming'])
assert 'Middle French indigne, from Latin indignus' in sources['indign'][0]['etymology_text']
assert sources['indignatio'][0]['etymology_text']=='From Latin indignātiō. Doublet of indignation.'
assert sources['indignify'][0]['etymology_text']=='From Latin indignus (“unworthy”) + -fy.'
notes={
'indign':{'finding':'Distinct direct adjective indefinite archaic spellings indign/indigne from Latin indignus through French, never through an -atio or -itas noun. All attested senses unworthy/disgraceful/unbecoming. Exact edge stays on predecessor.', 'primary':'https://www.ahdictionary.com/word/search.html?q=+INDIGN','independent_original':'https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language_-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=83'},
'indignify':{'finding':'Frozen direct indignus+-fy; Century Dictionary prints alternative un-/negative-in + dignify or indign + -ify. Neither path passes indignatio or indignitas. Spenser quotation spells indignifyde; gloss defines treat unworthily not a borrowing from indignity. Exact edge stays on predecessor.', 'primary':'https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language_-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=83'},
'indignatio':{'finding':'Learned rhetorical exact Latin noun; captured English loan and other-context Latin hits conservatively together. The same terminal is a potential rival under indignatio and not under independently approved indignitas. BBAW Lewis-Short explicitly head indignatio ← indignor and its rhetorical-speech use. Rank receipt charges its numerical cap in both children to avoid any unstated exclusion.', 'primary':'https://cld.bbaw.de/lemma/lat/indignatio'}}
B0=b['targets']['indignatio'];W0=w['targets']['indignatio'];assert len(B0['joins'])==len(W0['joins'])==9
assert [x[:2] for x in B0['joins']]==[x[:2] for x in W0['joins']]==[['indignatio'[:i],'indignatio'[i:]] for i in range(1,10)]
for _,_,u,l in B0['joins']:assert u==sum(min(x,y) for _,x,y in l)
# The frozen rhetoric loan has no variant, plural or inflection. Count the wider repeated
# hyphen/case/postpunctuation normalized literal diagnostic. Exclude only the distinct
# already admitted noun indignation via terminal-n morphology and exact old owner route.
def literal(x):return norm(x)=='indignatio'
Ba=[(k,v) for row in J(BA).values() for k,v in row.items() if literal(k)]
Bc=sum(n for k,n in B0['joined'].items() if literal(k))+sum(z[2] for z in B0['joins'])
Wc=sum(z[2] for z in W0['joined_raw'] if literal(z[1]))+sum(z[2] for z in W0['joined_approved'] if literal(z[1]))+sum(min(p+r,q+s) for _,_,p,q,r,s in W0['joins'])
Bu=up(Bc,95796123)+sum(x[1] for x in Ba);Wu=up(Wc,1774340186)
assert B0['joined']=={'indignatio':1,'indignation':408} and Bc>0 and Wc>0
assert any(literal(x[1]) for x in W0['joined_raw'])
rows=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,main));r,rh=get(t,'model=?',(main,))
 old=p['recorded_competitors'];assert [z[1] for z in old]==['indign','indignatio','indignify']
 assert not r['open_internal_competitors'] and not r['open_prior_competitors'] and c.execute('SELECT * FROM stage643_prior_frontier_bound WHERE rank_table=? AND model=?',(t,main)).fetchall()==[]
 for k in (v,vv):
  kr,kp=map(json.loads,k['original_rank'][t]);assert kp['recorded_competitors']==old
 arch={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'; ar,arh=get(tab,'rank_table=? AND model=?',(t,main));assert ar['recorded_competitors']==old;arch[tab]=arh
  if k=='original_cap_model':se={x['candidate']:x['nonpoint_sources'] for x in ar['external_blocker_source_intervals']}
 sub=[x[1] for k,x in se['indignatio'].items() if 'hermit_' in k]; assert sub==[.00374,.002895] and se['indignatio'][B]==se['indignatio'][W]==[0,None]
 f=(math.log1p(Bu)+math.log1p(Wu)+math.log1p(sum(sub)/2))*100/(3*math.log(301))
 for target,n,floor in [(a,3769,18.111600731687798),(d,3772,11.072236806766341)]:
  q,qh=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,target)); rr,rrh=get(t,'model=?',(target,)); rep,=rr['documented_candidates'];assert rep['lexeme']==q['documented_representative']==f'et11:lexeme:{n}' and q['representative_F_lower']==floor==rep['F'][0] and rep['typed_frequency']
  assert q['status']=='coverage_recheck_required' and not q['recorded_competitors'] and not q['coverage_complete'] and not q['global_certified'] and not rr['open_internal_competitors'] and not rr['open_prior_competitors'] and rr['new_or_changed_model_competitor_coverage_requires_recheck'];assert f<floor
  out={}
  for i0,x in enumerate(old):
   k=x[1];one,=sources[k]; out[k]=dict(edge=x,archived_ordinal=i0,old_source_caps=se[k],edition_line=one['line'],physical_digest=one['sha_without_newline'],all_exact_senses=one['senses'],**notes[k])
   if k=='indignatio':out[k].update(F_max=f,numeric_in_BOTH_child_projections=True,source_candidate_caps={B:[0,Bu],W:[0,Wu]},token_upper=[Bc,Wc])
  rows.append(dict(model=target,rank_table=t,winner=rep['lexeme'],F=rep['F'],F_lower=floor,live_q_sha256=qh,live_rank_sha256=rrh,
   predecessor_q_sha256=ph,predecessor_rank_sha256=rh,owner_event_sha256=events[126 if target==a else 147][1],archived=arch,archived_full_comparator_roster=old,
   source_proofs=out,maximum_possible_F=f,recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=rows,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,BA)},events={k:q[1] for k,q in events.items()},no_membership_or_frequency_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
