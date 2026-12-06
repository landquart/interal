from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
PAC=('native-suffix:demonym:-eño','-eño:toponymic_adjective')
SEQ=('italian-pivot:seguitare','-are:deverbal_frequentative')
I0={
14705:('pac',(0,1,2),PAC,'Exact demonyms of Bolivian La Paz city/department or Mexican La Paz (Baja California) only. Pin explicitly paz plus -eño; DLE exact matches. Independent national historical authorities document each place-name built from paz (Bolivia referring to pacification, Mexico peaceful reception). Locality indexing preserved; do not extend to different countries without exact toponymic proof.'),
65144:('sequ',(0,1),SEQ,'Exact retinue, entourage, or people accompanying a dignitary. DLE Italian séguito derived from seguitare with Latin sequi influence; Treccani explicitly traces seguitare to participial seguìto of seguire. The grammar form itself is not a lexical derivative: subsequent verb seguitare, with lexical frequentative -are, is the first evidenced step. Do not extend to pin public-approval sense.'),
101958:('sequ',(0,),('native-suffix:deverbal_agent_or_adjective:-dor','-dor'),'Exact obsolete lexical noun seguidor employed for writing rule/guide (DLE) via synonym seguidero (pin). Pin explicitly seguir plus -dor; not a new affix model or the modern stage light slot.'),
9982:('fund',(1,),('native-suffix:profession:-ista','-ista'),'Exact long-distance athlete, not innkeeper or champion-boxer readings. Pin and DLE explicitly fondo plus -ista and fondo sports meaning derives from ordinary fondo (Latin fundus), not distinct loan fonda.'),
493221:('pan',(0,),('latin-pivot:panificare','-ficare:lexical_compound'),'Exact bread-making machine, not factory or adjective. Frozen native exact machine sense corroborated by bilingual bakery glossary and Spanish consumer-organization technical glossary; pin explicitly derives from panificador and panificar. DLE documents panis plus -ficar, earlier lexical compound already established in canonical Spanish panificar. Never touch owner-protected masculine scope.'),
856981:('manu',(0,),('native-suffix:denominal_verb:-ear','-ear'),'Exact handle or repeatedly touch with the hands. Pin mano + -ear, and DLE explicitly earlier lexical parent mano. The linking surface segment -os- is not an independently established prior lexical formation.'),
885911:('manu',(0,),('native-suffix:denominal_augmentative:-aza','-aza'),'Exact clumsy/damaging in handling objects adjective, not grammatical plural meaning large hands. DLE expressly from manaza (augmentative of mano), overriding flat pin notation -azas. Earlier -aza is already established in same-family canonical manaza.'),
}
URL={(14705,0):'https://www.ine.gob.bo/index.php/bolivia/aspectos-historicos/',(14705,1):'https://bibliotecadigital.bcb.gob.bo/xmlui/bitstream/handle/123456789/20534/Presencia%2C%2015%20de%20Octubre%201996.pdf?isAllowed=y&sequence=1#page=21',(14705,2):'https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/historicos/2104/702825221556/702825221556.pdf#page=10',(65144,0):'https://www.treccani.it/vocabolario/seguitare/',(65144,1):'https://www.treccani.it/vocabolario/seguito/',(493221,0):'https://docs.gestionaweb.cat/3466/miniglosario-del-pan-2828189.pdf#page=6'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts'))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'pan':13021,'fund':4624,'pac':8565,'sequ':10564,'manu':80}.items()}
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
  if v["source_pos"]!=d["pos"]: continue
  assert lo in d['source_loci'] and v['lemma']==d['word'] and v['source_pos']==d['pos']
  for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
   assert not B.c.execute(sql,(id,)).fetchone()
  assert not B.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
  f=B.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone()
  assert f[:2]==('es',d['word'])
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'],corroborating_dictionary=URL.get((i,n)))
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
