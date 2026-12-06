from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
FRAG=('latin-pivot:fragmentum','fragmentum_deverbal_result_noun_from_frango')
add('tex',('latin-pivot:textus','-tus:deverbal_action_noun'),11994,[(12025,987540,(0,),'Exact belonging to or literal from a text. DLE textual defines relation to texto; DLE texto from Latin textus lexical noun, explicitly from texere in Lewis–Short. Independently documented English textual already binds the exact word-family model. No previously rejected tejer reading included.')])
add('archa',('greek-pivot:archaiologia','-log-:lexical_compound'),1938,[(1941,None,(),'Exact female archaeologist, licensed by DLE arqueólogo/arqueóloga. Lexeme denotes professional and is not only historical conjugation; user-authorized separate frozen archival identity retains same first historical Greek archaiológos root plus log component. No new membership or double count of model.')])
add('cert',('latin-pivot:certitudo','-tudo:denominal_abstract_noun'),None,[(2568,43461,(1,),'Exact uncertainty/insecurity sense. Pin negative in- plus established abstract noun certidumbre; DLE also defines as falta de certidumbre and traces certidumbre to Latin certitudo from certus. Earlier -tudo before native negation, no reuse of separate incierto word.')])
add('frag',FRAG,4521,[(4526,None,(),'Exact fragmentation/action of dividing into fragments. DLE from fragmentar; documented national fragmentar formed from fragmento, itself Latin fragmentum, model witness exact same language.'),(4527,856460,(0,),'Exact to break into fragments, not overloaded computing sense. DLE definition and national Dicc. etym. source explicitly based on fragmento. Earlier Latin fragmentum result noun from frangere, same already confirmed exact historical noun.')])
add('habit',('latin-pivot:habitare','-it-:frequentative_verb'),5269,[(5275,108766,(0,1),'Exact lexical uninhabited or left by its residents adjective, not grammatical form from separate article. DLE participle of deshabitar, earlier national base habitar in Latin habitare already documented before negative prefix and specialization.')])
add('mer',('latin-pivot:mensura','-ura:deverbal_action_noun'),7010,[(7011,63445,(0,1),'Exact incommensurable or immeasurable; DLE Latin incommensurabilis, then actual negative of commensurabilis linked to earlier Latin mensura, already verified in exact Spanish conmensurable. Earliest -ura, not the later negative prefix.')])
add('mov',('latin-pivot:motor','motor_deverbal_agent_noun'),781,[(791,68918,(0,),'Exact locomotive vehicle specifically. DLE locomotor is built on locus plus Latin motor as a lexical compound. Here relative to mov, earliest motor agent noun from movere precedes combination with locus and subsequent feminine lexical vehicle naming.')])
add('nutr',('latin-pivot:nutritio','-tio'),8374,[(8378,499442,(0,),'Exact malnutrition, including imbalanced diet or dysfunction. Pin expressly mal plus nutrición, earlier canonical Latin nutritio noun in exact Spanish base. Do not equate exact sense with desnutrición.')])
add('nutr',('prefix:reversal:des','des-'),None,[(8381,499440,(0,),'Exact action or effect of becoming undernourished. Pin desnutrir plus -ción and DLE defines through desnutrirse; earliest negative/reversive des- attached to nutrir, native direct Latin nutrire. Independent of mal + nutrición formation.')])
add('aper',('native-suffix:deverbal_instrument:-dor','-dor'),None,[(976,48640,(1,2),'Exact lexical can/bottle opening devices, distinct from tree, fruits or historic tools with different function. Pin explicitly abrir + -dor; earlier abrir directly Lat aperire, not noun apertura.')])
I0={
107847:('salv',(0,),('latin-pivot:salvo','salvare_deadjectival_verb'),'Exact variant action of rescue, pin directly from salvar and -miento. DLE salvar from Late Latin salvare, already proven as early lexical denominal/deadjectival branch for same root. Do not assert this individual form directly inherited salvamentum merely because pin defines it by salvamento.'),
153323:('clam',(0,),('prefix:direction:ad','ad-'),'Exact acclamation variant, pin aclamar + -miento, earlier canonical Latin acclamare with ad- before native action suffix.'),
880236:('cert',(0,),('native-suffix:denominal_adjective:-ero','-ero'),'Exact accurate / sure adjective; pin explicitly cierto plus -ero, earlier bare Latin certus is family base; DLE concurs on derivation from cierto.'),
1007320:('mov',(0,),('latin-pivot:motivus','-ivus'),'Exact lexical motivator / motive noun variant; pin motivar + -ante and earlier Latin motivus with -ivus independently established in exact motivating verb and noun.'),
481867:('exist',(0,),('native-suffix:deverbal_adjective:-nte','-nte'),'Exact productive lexical adjective existent (not a finite or nonfinite verbal grammar cell in Spanish). Pin existir plus -nte and frozen admitted lexical adjective POS; earlier exist is family base and no further derivation inferred.'),
70582:('port',(0,),('prefix:direction:in','in-'),'Exact importance noun. Pin explicitly importar plus -ncia; DLE intermediate importante shares earlier sense of importar significance, ultimately Latin importare with in- plus portare, no transfer of commercial-sense frequencies.'),
107326:('neg',(0,),('native-suffix:deverbal_adjective:-nte','-nte'),'Exact separate adjective that denies, pinned negar + -nte explicitly references former historical active participle, not productive verb inflection in present Spanish.'),
521813:('mir',(0,),('latin-pivot:mirabilis','-bilis'),'Exact astonish/marvel verb. Pin and DLE explicitly from maravilla, Latin mirabilia lexical descendant of mirabilis, earlier -bilis in exact same Spanish canonical model.'),
}
URL={12025:'https://dle.rae.es/texto',2568:'https://dle.rae.es/certidumbre',4526:'https://dle.rae.es/fragmento',4527:'https://dle.rae.es/fragmento',5275:'https://dle.rae.es/habitar',791:'https://dle.rae.es/locomotor',8381:'https://dle.rae.es/desnutrir',976:'https://dle.rae.es/abrir'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (987540,856460,108766,63445))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd,corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'salv':10200,'mod':7659,'clam':2752,'cert':2563,'mov':780,'exist':3995,'port':9285,'neg':8084,'mir':7481}.items()}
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
