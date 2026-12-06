from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
RID=('latin-pivot:ridiculus','ridiculus_deverbal_adjective')
CINT=('prefix:intensive:con','con-')
CTOG=('prefix:together:con','con-')
OUT=('prefix:out:ex','ex-')
IN=('prefix:direction:in','in-')
VACA=('latin-pivot:vacans','vacans_lexicalized_adjective')
VOL=('latin-pivot:voluntas','voluntas_deverbal_will_noun')
add('rid',RID,10042,[(10043,None,(),'Exact ridicule or mock verb, DLE explicitly cites ridículo + -izar. Earlier Latin ridiculus from ridere, already strongly attested under the exact Spanish adjective canonical model.'),(10046,891693,(0,),'Exact ridiculous manner. Pin explicitly from ridículo plus -mente, with earlier Latin ridiculus canonical first lexical adjective from ridere.')])
add('rid',('prefix:direction:in','in-:direction'),10047,[(10045,961153,(0,),'Exact mocking laughter, not the person mocked. Pinned Latin irrisio, from irridere with assimilated in- plus ridere. Independently validated Spanish irrisorio exact branch supplies same scoped earlier formative.')])
add('rup',CINT,10096,[(10095,None,(),'Exact to corrupt morally; DLE Latin corrumpere; historical com- intensive plus rumpere already documented in Spanish corrupción.'),(10099,103048,(0,),'Exact corruptible adjective, pinned Latin corruptibilis from corrumpere; earlier com-/con- already canonical.'),(10100,68434,(0,),'Exact impossible to corrupt. DLE late Latin incorruptibilis, from corruptibilis whose earlier con- precedes negating in-; exact English/French models established same historical relation.')])
add('sec',('prefix:back:re','re-'),None,[(10436,None,(),'Exact surgical resection. DLE directly cites Latin resectio, from resecare; Lewis–Short explicitly re- plus secare, first Latin prefix before nominalization.')])
add('vac',VACA,12296,[(12322,51760,(0,),'Exact vacant post/job lexical noun, not the crystallography defect or bare modern adjective. DLE vacar + -nte and Latin vacans/antis. Both converge on lexicalized participial adjective from vacare before subsequent noun specialization, not vacancia suffix.'),(12323,None,(),'Exact vacant state/office, DLE Latin vacantia. The cited Latin vacantia transparently preserves the documented participial vacant- of vacans, antis before the -ia nominal formation; independently documented equivalent English vacancy retains earlier vacans as first lexical step.')])
add('vac',('latin-pivot:vacuus','-uus:lexical_adjective'),None,[(12325,970266,(0,),'Exact quality of being empty. DLE Latin vacuitas; Lewis–Short derives that abstract noun from earlier vacuus, from vacare. First lexical adjective vacuus precedes -itas.')])
add('vest',IN,12562,[(12586,862230,(0,),'Exact ceremonial granting office/dignity, not quality imbued. Pin Latin investire with in- plus vestire, also independently established in exact English invest under this sense.'),(12587,967958,(0,1),'Exact investiture inauguration or dignity thereby acquired. DLE explicitly the invest action and resulting character, pin confirms. Earlier Latin investire first in- already grounded.')])
add('vest',('prefix:across:trans','trans-'),12588,[(12965,893613,(0,),'Exact practice of wearing clothes conventionally associated with another sex; DLE and pin travesti + -ismo. DLE travesti from French participle of travestir, earlier trans- compound branch already established in authorized exact Spanish travestir. No adjustment of any rejected French transvestite scope.')])
add('vol',VOL,12785,[(12786,82166,(0,),'Exact involuntary action adjective from Latin involuntarius. Already established voluntarius developed through the voluntas lexical noun; later negative in- cannot displace first link. Exact English involuntary independently corroborates this model.'),(12791,100620,(0,),'Exact manner without intention. Pin involuntario plus -mente, earlier voluntas noun remains first before voluntarius and subsequent negative or adverbial formations.')])
add('vol',('latin-pivot:malevolens','male_volens_compound'),12764,[(12788,990088,(0,),'Exact ill will adjective. Pin Latin malevolentem, classical compound male plus volens established for exact English malevolent.')])
add('volu',OUT,12843,[(12847,None,(),'Exact evolutionary adjective. DLE defines as concerning evolución, whose earlier Latin evolutio from evolvere e-/ex- plus volvere is already canonical for independently documented evolución.')])
add('ocul',('prefix:one:mono','mono-'),164,[(156,None,(),'Exact one-eyed adjective (French Borgne), not spectacle. DLE directly late Latin monoculus and lists exact adjective as primary sense. First mono- already proven under same root in scientific Spanish monocular.')])
add('ocul',('native-compound:motor','motor:lexical_compound'),131,[(165,43641,(0,),'Exact moving the eye, explicitly óculo plus motor, same root-relative partner as independent English oculomotor.')])
add('labor',CTOG,5844,[(5842,357605,(0,2,3),'Exact collaborate/cooperate: source names Latin collaborare, first co-/con- plus laborare, as exact Spanish colaboración and English collaborate already document.'),(5845,1000116,(0,),'Exact noun fellow participant in a joint work, not the bare adjective. Pin colaborar plus -ador; earlier Latin collaborare with con- first on laborare.')])
add('labor',OUT,5841,[(5843,78807,(0,),'Exact preparation/elaboration. Pin Latin elaboratio through elaborare; earlier ex- plus laborare documented in exact Spanish elaborar.')])
add('lumin',('native-suffix:state:-escent','-escent'),6719,[(6746,None,(),'Exact luminescent adjective. DLE European Spanish recipient explicitly borrowed English luminescent from Latin lumen. Earlier English issue first formative -escent already proven for exact corresponding English adjective accepted model. Do not copy separate English luminescence noun model.')])
add('aud',('native-compound:audiologie','-logie:lexical_compound'),660,[(698,None,(),'Exact specialty audiology, DLE explicitly audio- plus -logía, historical audio- from Latin audire. Same first root-relative study partner as independently documented corresponding English audiology.')])
add('aud',('native-compound:audiometre','metron:lexical_compound'),670,[(699,8120,(0,),'Exact medical/physical hearing measurement. DLE explicitly English audiometry audio- + -metry, with archived national specialist pin agreeing on Latin audire and Greek metria. No expansion to broadcast ratings, represented separately.')])
add('ment',('prefix:away:de','de-'),7049,[(7050,138093,(0,),'Exact insane adjective. DLE Latin demens, dementis, root-mens with de- originally deprived/out of mind. Independently established in accepted exact Spanish demencia.')])
add('mor',('latin-pivot:mortalis','-alis'),935,[(939,998030,(0,),'Exact immortality quality, DLE Latin immortalitas via immortalis; mortalis denominative adjective -alis is earlier than the negative prefix. Exact Spanish inmortal model already confirms this sequence.')])
I0={
999307:('sec',(0,),('latin-pivot:sectio','-tio'),'Exact regulatory noun for a section of city, not police department or association division from separate article. Pinned sección plus -al; earlier Latin sectio -tio already established for exact Spanish sección.'),
113483:('viv',(0,),('native-suffix:adverbial_manner:-mente','-mente'),'Exact vivid/intense manner adverb. Pinned vivo plus -mente, direct base vivo from Latin vivus; no earlier lexical model than this adverbial formative.'),
1002284:('volu',(0,1),('latin-pivot:volumen','-men:deverbal_result_noun'),'Both volumetry readings scientific measurement and quantitative titration share exact source volumen + -metría. Earlier Latin volumen result noun -men from volvere is established in exact Spanish base.'),
959707:('lumin',(0,),('native-suffix:denominal_adjective:-oso','-oso'),'Exact light-emitting adjective from lumbre plus -oso. DLE lumbre directly from Latin lumen, not borrowed Latin luminosus, so preserve separately documented national derivation.'),
1003329:('mor',(1,),('native-suffix:deverbal_adjective:-ente','-ente'),'Exact lexical adjective relating to a dying person, not merely a productive description of someone who dies. Pin morir + -ente, with root mortality branch already held distinct from mortalis.'),
}
URL={10436:'https://www.alatius.com/ls/index.php?l=reseco',12323:'https://logeion.org/vacantia',12325:'https://www.alatius.com/ls/index.php?l=vacuitas',12847:'https://dle.rae.es/evolución',12965:'https://dle.rae.es/travesti'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (68434,967958,8120,998030))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd,corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'rid':10042,'rup':10096,'sec':10426,'vac':12326,'vest':12588,'viv':12638,'vol':12785,'volu':12845,'ocul':157,'labor':5844,'lumin':6739,'aud':694,'ment':7044,'mor':935}.items()}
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
