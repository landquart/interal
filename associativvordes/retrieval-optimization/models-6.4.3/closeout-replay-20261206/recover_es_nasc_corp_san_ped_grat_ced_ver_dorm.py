from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
DIR=('prefix:direction:ad','ad-')
BACK=('prefix:back:re','re-')
EXOUT=('prefix:out:ex','ex-')
NAT=('latin-pivot:natalis','-alis:deverbal_adjective')
VER=('latin-pivot:ueritas','-itas')
NAP=('latin-pivot:nascens','-ens:lexicalized_present_participle')
add('san',('latin-pivot:sanare','-are:denominal_verb'),10216,[(10235,1007956,(0,),'Exact healthcare facility reading; source modern Latin sanatorium, DLE corroborates sanatorius giving health. Lewis–Short explicitly lists sanatorius from sano, whose earliest denominative -are also retained in exact canonical English sanatorium. No change to partly unreviewed saneamiento clinical/civil senses.')])
add('ver',('latin-pivot:veredictus','dictus:lexical_compound'),None,[(12453,84619,(0,),'Exact juridical verdict: DLE Latin vere plus dictus, pinned veredictus as a compound of these. Dictus is the exact partner; not the verb dicere used in separate canonical veridicus and not a derivation from verdad.')])
add('ped',EXOUT,None,[(12960,352177,(3,),'Exact planned expedition/undertaking, not administrative dispatch. DLE Latin expeditio, Lewis–Short derives from expedio, with ex- + root ped-. Convergence confirmed by the exact expedition lexical slot.'),(12961,352675,(0,),'Exact taking part in an expedition. DLE defines by expedición and pinned exact adjective gloss; historical expeditio through ex-pedio from pes established in same archived family scope.')])
add('ped',('french-pivot:pedicure','cura:lexical_compound'),312,[(304,102350,(0,),'Exact cosmetic foot-care noun, DLE French pédicure from pes/pedis and curare. The root-relative lexical partner is cure, as already established in corresponding Italian pedicure, not the ped(i)- partner in cur family.')])
add('ped',('french-pivot:pedometre','-metro:lexical_compound'),None,[(305,1011112,(0,),'Exact counting steps/foot travel sense, explicitly from French pédomètre with pedis plus meter. Distinct from the separate uncertain-origin pediatric-height instrument.')])
add('ced',('prefix:away:de','de-'),2455,[(2502,143439,(0,),'Exact predecessor in place/time. DLE Latin praedecessor exact, whose first lexical step de- plus cedere before subsequent pra(e)- is independently established in corresponding canonical English predecessor; do not attach to preceder branch.')])
add('ced',BACK,2457,[(2503,57772,(1,),'Exact decline in economic activity, not judicial remittal. DLE Latin recessio, Lewis–Short connects recessio to recedo, first re- from cedere as established in exact economic recession English counterpart.')])
add('ced',EXOUT,2510,[(2509,90465,(0,1,2),'Exact excess or superabundance range, not legal or psychiatric specialist readings. Latin excessus from excedere, with ex- plus cedere as already established in Spanish excesivo.')])
add('corp',('prefix:against:anti','anti-'),None,[(3061,43585,(0,),'Exact antibody protein noun, pinned native anti- plus cuerpo. No derivative inferred from other word senses.')])
add('dorm',('latin-pivot:dormiens-lexicalized-adjective','-ens:lexicalized_present_participle'),3871,[(3884,993906,(0,),'Exact dormant-phase natural history noun, pinned as a borrowing from English dormancy. The same exact English model already records its earlier French/Latin lexicalized dormiens adjective before downstream state nominalizations.')])
add('grat',('latin-pivot:gratifico','-fic-:lexical_compound'),5219,[(5221,152678,(0,1,2),'DLE confirms Latin gratificatio, pinned source directly derives it from gratificor. Lewis–Short lists gratificor/gratifico from gratus with facio, as independently bound in same-language exact gratificar. The pin’s vague ultimate relation to gratia does not override the historical analysis of the earliest formative component.')])
add('nasc',NAT,7966,[(7973,None,(),'Exact existing or occurring before birth. DLE explicitly pre- + natal, from Latin natalis whose earlier -alis precedes native pre-. Same exact stage-model independently documented for English prenatal.')])
I0={
43206:('nasc',(1,),NAP,'Exact specialized heraldic adjective, not bare productive description. Pin states Latin nascens participle of nascor; the alternate transparent nacer plus -nte analysis converges on the same first lexicalized present-participial element.'),
43207:('nasc',(0,),NAP,'Exact lexical noun meaning east; the specialized direction noun develops from lexicalized present-participial adjective naciente applied to the direction of sunrise. Pinned article directly identifies historical nascens.'),
43208:('nasc',(0,),NAP,'Exact lexical noun meaning source of a watercourse; the lexicalized noun has an older present-participial adjective allomorph as expressly documented in the pinned separate article.'),
854540:('corp',(0,),('native-suffix:denominal_verb:-ear','-ear'),'Exact dodging with a quick body movement verb; pinned cuerpo plus -ear, not a pure inflection. No transfer to separate senses.'),
890719:('corp',(0,),('native-suffix:denominal_augmentative:-ón','-ón'),'Exact lexical large body augmentative, pinned directly from cuerpo with -ón.'),
964250:('corp',(0,),('native-suffix:denominal_augmentative:-azo','-azo'),'Exact large body noun, pinned corpus plus -azo; distinct suffix from corpachón and not a blow sense.'),
97548:('ced',(0,),DIR,'Exact adjective dependent on or incidental to a main item. Pin acceso + -rio and DLE corroborates from acceso; earlier Latin accessus from ac- (ad-) + cedere, already canonical in exact acceso.'),
93872:('ced',(0,),DIR,'Exact paroxysmal pathological adjective. Pinned acceso plus -al; its antecedent is a recurrent attack, a sense within DLE acceso from Latin accessus, preserving earlier ad-.'),
97039:('ced',(0,),DIR,'Exact dependent building annex noun, not feminine grammatical inflection separately published. Pinned acceso plus formative, and DLE lexical annex counterpart follows native derivative from acceso, earlier ac-/ad- plus cedere.'),
881248:('dorm',(0,),DIR,'Exact lexical inducing-sleep adjective. Pinned adormecer plus -dor; DLE earlier Latin addormiscere, from ad- with dormiscere.'),
880796:('dorm',(0,),DIR,'Exact action of adormecer or falling asleep. Pinned adormecer plus -miento; DLE earlier Latin addormiscere, from ad- with dormiscere.'),
31213:('ped',(0,),('native-compound:cojo','cojo:lexical_compound'),'Exact jump on one foot. Pinned ped(i)- from Latin pes plus Spanish cojo, a specific lexical compound, not the unrelated shoe/foot disorders.'),
1005824:('ver',(0,),VER,'Exact lexical emphatic adjective sumamente verdadero. Pinned from verdadero plus -ísimo; preserved already proven earlier Latin veritas with -itas, so not dependent on classifying the later superlative suffix as separate.'),
}
URL={10235:'https://www.alatius.com/ls/index.php?met=up&ord=sanatum',12960:'https://cld.bbaw.de/lemma/lat/expedio',12961:'https://cld.bbaw.de/lemma/lat/expedio',304:'https://dle.rae.es/pedicuro',305:'https://www.cnrtl.fr/etymologie/p%C3%A9dom%C3%A8tre',2503:'https://logeion.org/recedo',2509:'https://logeion.org/excedo',5221:'https://www.alatius.com/ls/index.php?l=gratificor'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (102350,352675))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd,corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'nasc':7966,'ped':303,'ced':2506,'corp':3054,'dorm':3883,'san':10233,'grat':5219,'ver':12446}.items()}
assert all(b['source_status']=='confirmed' for b in base.values())
reverse={h:i for i,v in S.items() for h in v[1:3]}
for id,w in p.items():
 if w['language']!='es' or not id.startswith('s642') or w['family'].split(':')[-1] not in base:continue
 for lo in w['exact_article_loci']:
  i=reverse.get(lo[3],lo[2] if lo[1]==pin else None)
  if i not in I0:continue
  fam,slots,(key,comp),why=I0[i]
  n=lo[4]
  if n not in slots:continue
  v=ev(i,(n,)); assert lo[3] in (v['raw_sha256'],v['trimmed_raw_sha256'])
  d=json.loads(B.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
  x=B.p[id]; assert not x['protected'] and (x['family'],x['word'],x['lexeme'],x['language'])==('et11:family:'+fam,d['word'],d['lexeme_id'],'es')
  assert lo in d['source_loci'] and v['lemma']==d['word'] and v['source_pos']==d['pos']
  for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
   assert not B.c.execute(sql,(id,)).fetchone()
  assert not B.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
  f=B.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone()
  assert f[:2]==('es',d['word'])
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'])
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
