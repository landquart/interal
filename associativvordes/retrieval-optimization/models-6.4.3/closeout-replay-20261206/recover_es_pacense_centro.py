from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
I0={
18112:('pac',(0,1),('latin-pivot:pacensis','-ensis'),'Exact Beja and Badajoz only, not the American demonym. For Beja, the inscription Colonia Pax Iulia and the paired Roman Conventus Pacensis identify the original Pax/Pac- + -ensis. For Badajoz, DLE independently gives Latin Pacensis; episcopal documentary history dates the transferred title from the original Portuguese Beja diocese to medieval Badajoz, without endorsing the old false view that the city itself derives its name from an alleged local Roman Pax Augusta. Both exact senses share the earlier Latin lexical formative, not a Spanish -ense attached directly to Badajoz.'),
14705:('pac',(5,),('native-suffix:demonym:-eño','-eño'),'Exact La Paz Centro (Nicaragua) reading. The frozen lexical article explicitly derives from paz + -eño; Nicaraguan Academy historian Matus Lazo independently records the exact demonym under -eño, and Hernández Linarte transcribes the 1870 naming of Villa de La Paz for the site of the 1869 peace treaty, not a name of a different ancestral branch. The Central/Centro qualifier belongs to a later place-name distinction, not the demonym formative.'),
}
URL={18112:'https://dle.rae.es/pacense',14705:'https://www.laprensani.com/2004/10/24/editorial/950438-sobre-el-uso-de-los-gentilicios'}
PRIMARY={
18112:['https://tesauros.cultura.gob.es/tesauros/toponimiahistorica/1211767.html','https://tesauros.cultura.gob.es/tesauros/toponimiahistorica/1211809.html','https://chdetrujillo.com/dos-celebraciones-notables-de-la-archidiocesis-de-merida-badajoz/','https://www.dip-badajoz.es/cultura/ceex/reex_digital/reex_LXXIII/2017/T.%20LXXIII%20n.%201%202017%20en.-abr/90406.pdf#page=12'],
14705:['https://www.enriquebolanos.org/media/publicacion/RevistaTemasNicaraguenses110junio2017.pdf#page=121'],
}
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
base={'pac':B.archive(8567)}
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
  v.update(reason=why,documentary_locators=PRIMARY[i],exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher=URL.get(i,'https://dle.rae.es/'+d['word']))
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],3)
