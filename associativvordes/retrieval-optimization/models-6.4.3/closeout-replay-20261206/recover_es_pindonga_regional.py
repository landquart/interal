from recover import *
q=Path(sys.argv[1]);b=Batch(q)
p={d['scope']:d for d in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
scope='s642:membership:6d20bf69c41e37c60fbfa901285fb6012a9570df7002276e18c3f04eba902869'
d=p[scope];x=b.p[scope];assert d['family']==x['family']=='et11:family:pend' and not d['protected']
ed='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';line=54051
j,h,t=source(T/'es.gz',{line},ed)[line]
assert j['word']==d['word']=='pindonga' and j['lang_code']=='es' and j['pos']=='adj'
l=d['exact_article_loci'][0];assert l==['es',ed,line,h,0] and j['senses'][0]['glosses']==['De segunda marca.']
i=json.loads(b.c.execute('select payload from intake_identity where id=?',(scope,)).fetchone()[0]);assert l in i['source_loci'] and i['production'] is False
for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
 assert not b.c.execute(sql,(scope,)).fetchone()
assert not b.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
ws='s642:membership:d1db1decb88d4544f717ac0336b4bc3a4f5b86c4ddff5dec4c9c6415b9fdb849';w=json.loads(b.c.execute('select m.payload from membership m join binding z on m.id=z.membership_id where m.id=?',(ws,)).fetchone()[0]);assert w['documented_model']=='stage643:model:pend:es:native-suffix:derogatory_person:-onga' and w['documented_first_component']=='-onga'
f=b.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone();assert f[:2]==('es','pindonga')
v=dict(exact_authorized_scope_locus=l,lemma='pindonga',publisher='https://www.aal.edu.ar/BID/bid106.pdf#page=31',documentary_locators=['https://glotopolitica.com/2019/08/06/pindonga-cuchuflito-y-cadorna-cuando-la-lengua-informal-se-mete-en-la-campana/','https://dle.rae.es/pindonga'],historical_model_witness_scope=ws,historical_model_witness_payload_sha256=H(C(w).encode()),source_edition_sha256=ed,original_line=line,raw_sha256=h,trimmed_raw_sha256=t,source_pos=j['pos'],sense_slots={0:j['senses'][0]['glosses']},stated_etymology=j['etymology_texts'],reason='Exact independent evidence for Argentine second-rate-brand adjective. Argentine specialist Oscar Conde identifies the original Spanish pindonga as one constituent of a later cross with Lunfardo poronga and documents exact metaphor of an inferior brand already habitual; this gives historically witnessed use of donor, not generic similarity or simple transfer from one meaning. The exact Argentine frozen row directly says pender + -onga and the separate historically bound Spanish constituent supplies the same earliest root-relative -onga. Retain blend in proof, but do not modify older bound noun or infer other Argentine meanings.', preserves_inbound_blend_attestation=True)
b.out.append(dict(x,scope=scope,sense=i['sense_id'],first_component_proven=True,documented_model=w['documented_model'],documented_first_component=w['documented_first_component'],authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(i).encode()),proof=v))
b.write(sys.argv[2],1)
