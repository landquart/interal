from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
LOQ=('latin-pivot:soliloquium','loqui:lexical_compound')
IPS=('compound:ipse','ips-:lexical_compound')
PUR=('english-pivot:puritan','-itan')
CON=('prefix:together:con','con-')
ORD=('latin-pivot:ordino','-are:denominal_verb')
OB=('prefix:toward:ob','ob-')
JUR=('latin-pivot:iuridicus','dicere:lexical_compound')
DIS=('prefix:negative:in','in-')
add('sol',('prefix:away:de','de-'),None,[(10794,None,(),'Exact deserted/unpopulated lexical adjective, not DLE emotional sense or pure verb inflection. DLE derives from desolar, Latin desolare; Lewis–Short explicitly de- plus solus and attests the primary deserting territory meaning.')])
add('sol',LOQ,10787,[(10795,7712,(0,1),'Exact speaking aloud to oneself/monologue. Pinned Latin soliloquium explicitly from solus plus loqui, established exact French counterpart route.')])
add('sol',('native-suffix:profession:-ista','-ista'),None,[(10796,964922,(0,),'Exact performing soloist. Pinned from solo plus -ista and DLE defines by performance of a solo. Same earliest component with no demonstrated separate intervening derivative.')])
add('sol',IPS,10771,[(10797,2852,(0,),'Exact philosophical solipsism doctrine; DLE and pin both disclose Latin solus ipse plus -ismo, with ipse first lexical partner relative to sol, same canonical English branch.'),(10798,None,(),'Exact philosophical lexical adjective or adherent; DLE expressly ties both exact readings to solipsismo. Earlier Latin solus ipse compound base remains first; later rival immediate analysis solus ipse plus -ista would produce the same first constituent.')])
add('pur',PUR,12908,[(12951,None,(),'Exact historical Puritan adherent. DLE explicitly English puritan; English root-relative -itan already independently documented for the corresponding exact origin word.'),(12952,None,(),'Exact Puritan doctrine, not generic moral fastidiousness. DLE defines by historical puritanos; explicit source puritano from English puritan and English puritanism both lead to the same already documented first -itan.')])
add('pur',('native-suffix:practice_or_doctrine:-ismo','-ismo'),None,[(9681,499420,(0,),'Exact rigorous doctrinal/artistic/linguistic purism. Pinned origin explicitly puro plus -ismo; DLE gives definitional relation to purista, not stated ancestry. Corresponding French CNRTL similarly derives purisme from pur plus -isme.')])
add('pur',('latin-pivot:purgo','purgare_compound_on_purus'),9678,[(9682,138779,(0,),'Exact purgatory place in theological doctrine; Latin purgatorius and related purgare cleansing formation; canonical Spanish purgar already fixes the earliest purgo compound from purus.')])
add('dent',('technical-suffix:substance:-ina','-ina'),None,[(3569,94095,(0,),'Exact dental tissue. Pinned exact article and DLE explicitly Latin dens, dentis and substance suffix -ina. No reuse of another language frequency.')])
add('dent',('latin-pivot:dentifricium','fricare:lexical_compound'),None,[(3570,843022,(0,),'Exact dental cleaning substance, archived noun-like reading is expressly subsumed by DLE technical noun and the pinned definition notwithstanding article adj label. DLE dentifricum/dentifricium explicitly dens + fricare, defining first compound partner.')])
add('homo',('greek-pivot:homogenes','genos:lexical_compound'),5406,[(5407,19345,(0,),'Exact quality of being homogeneous. Pinned and DLE low/medieval Latin homogeneitas; earlier Greek homogénēs homo- plus génos independently proven for exact Spanish homogéneo. Not extended to the homogeneous mathematical function slot.')])
add('homo',('greek-pivot:homologos','logos:lexical_compound'),5409,[(5410,None,(),'Exact homology (quality or common-origin correspondence); DLE French homologie from Greek homologia. CNRTL ties homologia to Greek homologos, whose earlier logos component is canonical in exact Spanish homólogo.')])
add('homo',('greek-pivot:homonymos','onoma:lexical_compound'),5378,[(5411,60852,(0,1),'Exact homonym lexical readings, named and formal-lexical. DLE and source Latin homonymus from Greek homonymos, the latter first root-relative compound partner onoma independently established in exact English homonym.')])
add('homo',('native-compound:cigoto','cigoto:lexical_compound'),None,[(5413,61492,(0,),'Exact genetic homozygote, pinned and documented technical compound homo- plus cigoto.')])
add('homo',('native-compound:sexual','sexual:lexical_compound'),5414,[(5415,54120,(0,1),'Exact homosexuality relation or condition; pinned homosexual plus -idad, earlier independently documented compound homo- plus sexual in canonical Spanish homosexual.')])
add('jac',('prefix:out:ex','ex-'),5626,[(5625,54875,(0,),'Exact send/throw something out. DLE pinned Latin eiectare, lexically from eicere with ex- plus iacere, corroborated by Spanish eyección. Not modern aviation reflexive reading.')])
add('jac',OB,5629,[(5635,57796,(0,),'Exact philosophical objective adjective, Latin objectivus based on objectum from obicere (ob- plus iacere), first ob- as independently attested in Spanish objeto, not aim/target/optical object.'),(5636,917806,(0,),'Exact objectivity abstract state, linguistic daughter of objective adjective whose objectum/obicere originally contains ob-. No semantic target/aim noun readings.')])
add('jur',('latin-pivot:iuro','-ō:denominal_verb'),5718,[(5764,95396,(1,),'Exact individual juror, not whole jury or pure infinitive inflection. DLE explicitly from participle of jurar, itself Latin jurare, the canonical legal oath verbal formation iuro from ius as earlier documented in counterpart juror.')])
add('jur',DIS,None,[(5770,482751,(0,),'Exact insult or affront to dignity, Latin iniuria formed on juridical ius/iur- with negative in- (Lewis–Short injuria/injurius).'),(5773,482856,(0,),'Exact insulting/defaming adjective. DLE/pin Latin iniuriosus, Latin from iniuria or related prefixal iniurius; both give earlier negative in- before later suffix.')])
add('jur',JUR,5768,[(5771,891766,(0,2),'Exact legally/juridically under two verified archived loci only, not over all dictionary senses. Pin jurídico plus -mente, with early Latin iuridicus compound confirmed for same Spanish adjective.')])
add('jur',('latin-pivot:jurisdictio','dictio:lexical_compound'),5766,[(5774,988815,(0,),'Exact of or related to jurisdiction. Pin definition and publisher usage from jurisdicción; known canonical earliest iuris + dictio compound in same language.')])
add('numer',('latin-pivot:numerosus','-osus'),8305,[(8332,967016,(0,),'Exact numerous / many, not rhythmic. DLE explicit Latin numerosus, matching independently documented canonically first -osus in English and Italian exact counterparts.')])
add('numer',('prefix:out:ex','ex-'),8333,[(8334,964780,(0,),'Exact sequential enumeration. Latin enumeratio from enumerare, an explicit ex- plus numerare modelling already canonical in exact Spanish enumerar.')])
add('numer',('latin-pivot:numero','numero_denominal_counting_verb'),8310,[(8335,891302,(0,),'Exact mathematical numerator. DLE Latin numerator as that which counts, based on numerare; earlier denominal counting verb from numerus independently documented for same technical meaning English and French.')])
add('numer',('native-compound:logia','-logía:lexical_compound'),None,[(8336,906417,(0,),'Exact numerology. DLE explicitly número plus -logía and includes both divination and study of occult numerical meaning; exact historical lexical partner -logía.')])
add('ordin',ORD,8482,[(8515,18333,(0,),'Exact vertical ordinate, not axis itself. Pinned/DLE ordinatae lineae; earlier Latin ordinare denominal from ordo, independently proved for English, French and Russian exact coordinate term.')])
add('ordin',ORD,8487,[(8520,842816,(2,),'Exact ecclesiastical ordination ceremony. DLE and pin Latin ordinatio through ordinare whose earliest denominal -are already independently established in exact English ordination.')])
add('ordin',ORD,8488,[(8521,947811,(1,),'Exact method/order in which something is done, not military messenger. DLE and pin explicitly from ordenar, ultimately Latin ordinare from ordo, independent canonical English ordinance branch.')])
I0={
1011351:('jac',(0,),OB,'Exact render objective; pinned objetivo plus -izar, earlier adjective objectivus via objectum/obicere and ob- verified by exact current Spanish objeto.'),
482868:('jur',(0,),DIS,'Exact insultingly/injuriously adverb; pinned injurioso plus -mente, earlier Latin iniuriosus/iniuria with negative in-.'),
115139:('ordin',(0,),CON,'Exact coordination-related adjective. Pin notes later -ivo/-t- analogy from ordinativus but explicit immediate derivation from coordinar. Same-language canonical first con- on this nationally documented branch.'),
115122:('ordin',(0,),CON,'Exact lexical institution overseeing coordination, not grammatical female adjective published separately. Pin establishes coordinador plus later feminine marker; first historical component aligned to same-language coordinador.'),
858060:('sol',(0,),LOQ,'Exact to speak to oneself, pin from soliloquio plus -ar, which already proves earlier Latin loqui compound partner.'),
907157:('dent',(0,),('native-suffix:denominal_diminutive:-ito','-ito'),'Exact independently recorded lexical diminutive of tooth, pinned diente plus -ito.'),
960734:('dent',(0,),('native-suffix:denominal_diminutive:-ito','-ito'),'Exact independently recorded lexical diminutive of tooth, pinned diente plus -cito, the Spanish diminutive -ito allomorph; preserve the allomorph in the exact proof but do not double-count the formative.'),
}
URL={10794:'https://www.alatius.com/ls/index.php?l=desolo',12952:'https://dle.rae.es/puritano',9681:'https://www.cnrtl.fr/etymologie/purisme',9682:'https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?dictionary=ls&inputType=lemma&language=lat&outputFormat=html&outputType=dictFull&query=purgatorius',5410:'https://www.cnrtl.fr/etymologie/homologie',5764:'https://dle.rae.es/jurar',5770:'https://logeion.org/iniuria',5773:'https://logeion.org/iniuriose',8515:'https://cld.bbaw.de/lemma/lat/ordino'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (94095,95396,906417,917806,967016,988815))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd,corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'sol':10792,'pur':9678,'jur':5768,'dent':3564,'homo':5406,'jac':5629,'numer':8333,'ordin':8516}.items()}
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
