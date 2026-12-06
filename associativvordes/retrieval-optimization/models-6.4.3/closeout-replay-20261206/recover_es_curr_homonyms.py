from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
B=Batch(Path(sys.argv[1])); W={x['scope']:x for x in map(json.loads,gzip.open(Path(sys.argv[1])/'plan/work.jsonl.gz','rt'))}
N=('latin-pivot:currens','-ens:lexicalized_deverbal_adjective')

A={}
EAR=('native-suffix:deverbal_frequentative:-ear','-ear')
I0={
47435:((0,1),EAR,'Pinned corretear standard movement senses; RAE explicitly labels it frequentative of correr. Native source specifies -ear with intervening epenthetic -t-.'),
47436:((0,1),EAR,'Pinned same explicit correr + -ear with epenthetic -t- in itinerant commercial visits and pursuing senses, exact separate article slots.'),
912692:((0,1,2),EAR,'This homonym specifically derives from corretear and later -ón, retaining earlier frequentative of correr. RAE correntón 1 distinguishes the roaming and festive senses from corriente-based homonyms. All apply only to exact original article and sense hashes.'),
912693:((0,1),N,'This separate exact adjective of average size / low attractiveness is derived from corriente + -ón, using the ordinary sense of corriente, already lexicalized from currens. Distinct from correntón meaning lover of roaming.'),
912694:((0,),N,'This separate exact noun fast water flow derives from corriente + -ón; earlier lexicalized currens precedes the geographic augmentative.'),
9917:((0,),('latin-pivot:cursus','cursus_deverbal_action_noun'),'Exact person suffering diarrhea. Pinned derives cursiento from curso + -iento. RAE curso 7 independently gives diarrhea under Latin cursus; it is not guessed from ordinary course. This proves first cursus formation for the medical slot only; dirt and generic insult are held.'),
}
S=source(T/'es.gz',{50850,50851}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and j['etymology_texts']
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j['etymology_texts'],sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots); wd=B.archive(n)['word']; assert wd==pr['lemma']
 if n in (3295,3303):assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,'curr:es:'+key,comp,pr,witness=w)
base=B.archive(3291); assert base['effective_state']=='base_classification_only' and base['source_status']=='confirmed'
def intake(scope):
 z=B.c.execute('select payload from intake_identity where id=?',(scope,)).fetchone(); assert z
 d=json.loads(z[0]); assert d['production'] is False
 return d
def validate(scope,d,fam):
 x=B.p[scope]; assert not x['protected'] and (x['family'],x['word'],x['lexeme'],x['language'])==(fam,d['word'],d['lexeme_id'],'es')
 for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
  assert not B.c.execute(sql,(scope,)).fetchone()
 assert not B.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
 f=B.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone()
 assert f[:2]==('es',d['word'])
 return x,list(f[2:])
for scope,w in W.items():
 if w['family']!='et11:family:curr' or w['language']!='es' or not scope.startswith('s642'):continue
 for lo in w['exact_article_loci']:
  i=next((k for k,(j,h,v) in S.items() if lo[3] in (h,v)),None)
  if i not in I0:continue
  n=lo[4]; slots,(key,comp),why=I0[i]
  if n not in slots:continue
  d=intake(scope); x,f=validate(scope,d,'et11:family:curr'); v=ev(i,(n,))
  assert lo in d['source_loci'] and lo[3] in (v['raw_sha256'],v['trimmed_raw_sha256']) and v['lemma']==d['word'] and v['source_pos']==d['pos']
  v.update(reason=why,exact_authorized_scope_locus=lo,base_scope=I(3291),base_payload_sha256=H(C(base).encode()),publisher={'correncia':'https://www.asale.org/damer/correncia','correntada':'https://www.asale.org/damer/correntada'}.get(d['word'],'https://dle.rae.es/'+d['word']))
  if key==N[0]:v.update(earlier_exact_native_parent=ev(50851,(0,1)) if i==912694 else ev(50850,(2,)))
  if i==912692:v.update(earlier_exact_native_parent=ev(47435,(0,1)))
  if i==9917:v.update(intermediate_publisher='https://dle.rae.es/curso',publisher_sense='curso 7')
  B.out.append(dict(x,scope=scope,sense=d['sense_id'],first_component_proven=True,documented_model=P+'curr:es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=f,exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],11)
