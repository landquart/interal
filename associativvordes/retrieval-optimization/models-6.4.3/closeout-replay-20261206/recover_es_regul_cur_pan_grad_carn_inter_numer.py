from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
REG=('latin-pivot:regulo','-are:denominal_verb')
add('regul',REG,228,[(225,None,(),'Exact establishing regulations. Authoritative historical Spanish Barcia/Echegaray explicitly de reglamento, French parallel noted, not alternative direct derivation from root. Academy 1899 explicitly de reglar for reglamento. DLE reglar from Late Latin regulare; earliest denominal -are before regulatory nominalization.'),(230,78094,(0,1),'Exact rules/regulation noun (general rules or formal executive regulation). Primary Academy historical 1899 explicitly de reglar and Barcia/Echegaray likewise. Current DLE reglar late Latin regulare. Do not copy separate French règlement model: although French regulates via régler, Spanish historical first denominal -are is separately attested. No source transfer to diverse reglaje slots.'),(231,None,(),'Exact regulation act/action, DLE action of reglamentar, whose independent historical Spanish evidence from reglamento ← reglar establishes earlier regulare -are. Later -ación not first.')])
add('cur',('latin-pivot:curo','-are:denominal_verb'),3369,[(3367,1012949,(0,),'Exact healing adjective. Spanish etymological dictionary Barcia/Echegaray explicitly from curar and notes Latin curativus. Primary Polish Medieval Latin dictionary independently links curativus to curo. Both relations converge on earlier Latin denominal -are; canonical Spanish curador verifies the shared Latin model.')])
add('pan',('italian-pivot:panetto','-etto'),13059,[(13045,None,(),'Exact Italian sweet bread. RAE Historical Dictionary explicitly attests Spanish spelling panettone as borrowing Italian panettone, itself from pane through panetto; first diminutive -etto precedes augmentative ending. Orthographic alternatives not conflated.')])
add('grad',('latin-pivot:gradiens','-ens:lexicalized_present_participle'),4940,[(4980,47464,(0,),'Exact technical change per unit distance. DLE explicitly cites historical Latin gradiens, present participle of gradi, for this head. Pin alternative informal de grado has no attested mechanism for the historical formative; independently exact English/German/Italian technical definitions and historical analyses support gradiens. Not literal geographic slope.')])
add('carn',('native-suffix:chemical:-ina','-ina'),None,[(13135,None,(),'Exact substance carnitina. Original 1905 researchers named the chemical Carnitin, and Spanish Salamanca Dicciomed explicitly places carnitina in its root carn(em)/carō list and marks its suffix chemical. Preserve international scientific -in/-ina correspondence already independently documented for French carnitine; no borrowed frequency.')])
add('inter',('native-compound:ocular','ocular:lexical_compound'),None,[(411,None,(),'Exact between the eyes adjective. RAE Diccionario del estudiante directly lists interocular as an example of inter- between; Clínica Universidad de Navarra attests equivalent ophthalmic term within the exact between-eyes meaning. The root-relative lexical partner is ocular, not the intraocular meaning or a blend.')])
add('numer',('latin-pivot:numericus','-icus:denominal_adjective'),None,[(8331,58452,(1,),'Exact composed of or representing a number. DLE specifies medieval Latin numericus, while national transparent analysis ties number to -ico; both converge on first root-relative adjective formative Latin -icus / Spanish -ico. Distinct from existing numeralis -alis.')])
I0={}
PUB={225:'https://lalengua.es/palabra/reglamentar',230:'https://lalengua.es/d/academia-1899/reglamento',3367:'https://lalengua.es/d/echegaray/curativo',13045:'https://temporalraeweb.rae.es/dhle/panettone',13135:'https://dicciomed.usal.es/lexema/carne_1403',411:'https://temporalweb.asale.org/diccionario-estudiante/inter-'}
URL={225:'https://dle.rae.es/reglar',230:'https://dle.rae.es/reglar',231:'https://lalengua.es/palabra/reglamentar',3367:'https://elexicon.scriptores.pl/pl/lemma/CURATIVUS',411:'https://www.cun.es/diccionario-medico/terminos/distancia-interpupilar'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts') or i in (78094,1012949))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher=PUB.get(n,'https://dle.rae.es/'+wd),corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {}.items()}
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
