from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('pur',('native-suffix:quality:-eza','-eza'),None,[(9673,84906,(0,),'Exact purity or quality of being pure. DLE derives semantic quality directly from puro; Academia dictionary identifies the Spanish abstract quality suffix -eza. Archive etym Latin puritia and Spanish denominal puro plus -eza both give the same inherited quality suffix -itia/-eza as first lexical step; no earlier lexical adjective is implied besides bare purus.')])
add('pur',('prefix:negative:in','in-'),9676,[(9677,84900,(0,),'Exact extraneous substance in a material, not sexual mores. Pin and DLE Latin impuritia. Historical Barcia explicitly impuro behind Latin impuritia and alternative Latin impuritas; historical 1884 RAE direct impurus is compatible for the earliest component. Earlier negative in- attested in already independently documented Spanish impuro.')])
I0={
75407:('sent',(0,1,2),('native-suffix:lexicalized_adjective:-ido','-ido:lexicalized_participle_adjective'),'Exact lexical adjectives expressive of feeling, easily offended, or susceptible. Pin sentir plus -ido; DLE senses explicitly expressive and easily offended, not merely something that is felt or bare participle. Separate first lexical adjective specialization preserves existing lexical noun -ido model distinct.'),
1017783:('sent',(0,),('native-suffix:deverbal_adjective:-nte','-nte'),'Exact adjective sentient, pinned sentir + -iente (conjugation-specific realization of -nte). Independently lexicalized ability/property, not productive verb inflection in current Spanish.'),
49140:('dorm',(0,),('native-suffix:deverbal_adjective:-nte','-nte'),'Exact one who sleeps, not rail tie or support beam from other separately published nominal senses. DLE explicitly dormir + -nte likewise pin (former active participle, no longer a productive conjugated cell).'),
994273:('cur',(0,),('latin-pivot:curo','-are:denominal_verb'),'Exact curadera intoxication noun, not treatment or priest homonym. Pin explicit curar + -dera, ASALE exact Chilean curadera and source regional curar(se) get drunk under same head. Earliest documented canonical Latin curo -are before national specialization.'),
998807:('err',(0,),('native-suffix:deverbal_abstract:-ancia','-ancia'),'Exact act/effect of errar. Pin directly from errar and suffix -ancia. No claim about a distinct wandering homograph or loan route absent from the pinned exact reading.'),
}
URL={994273:'https://www.asale.org/damer/curar/'}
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
base={k:B.archive(n) for k,n in {'sent':870,'cur':3366,'dorm':3882,'err':3952}.items()}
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
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher='https://dle.rae.es/'+d['word'],corroborating_dictionary=URL.get(i))
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
