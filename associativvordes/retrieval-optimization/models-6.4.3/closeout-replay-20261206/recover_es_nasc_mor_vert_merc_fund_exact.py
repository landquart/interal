from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
I0={
43206:('nasc',(0,),('latin-pivot:nascens','-ens:lexicalized_present_participle'),'Exact lexical adjective arising, being born or beginning; DLE expressly gives this adjectival value and nacer + -nte alongside Latin nascens. Independent adjacent heraldic and lexical noun senses are already modeled with the same first earlier historical participial adjective.'),
1003329:('mor',(0,),('native-suffix:deverbal_adjective:-ente','-ente'),'Exact lexical adjective one who dies; pinned morir + -ente, with an autonomous adjective entry not marked as a grammatical verb cell. Same national morphological formation as the separately approved specialized relating-to-death adjacent sense.'),
994439:('vert',(0,),('prefix:back:re','re-'),'Exact archaic nominal reversed collar (gola reversa), not the separate automotive operation or grammar feminine adjective head. Pinned reverso plus later morphological feminine marker and DLE exact distinct reversa from reverso; Spanish reverso has independently documented early Latin reversus from revertere, re- plus vertere.'),
81317:('vert',(0,1),('native-suffix:denominal_adjective:-al','-al'),'Exact lexical poetry-related adjective and capital-letter adjective. Pin directly from verso with suffix -al, and DLE explicitly cites historical typography use because letters were placed at the start of verses. Verso in this exact poetic branch is the archived base head; no transfer from versear or versátil.'),
282129:('merc',(0,),('latin-pivot:mercor','mercari_denominative_verb_from_merx'),'Exact capitalized period name of European mercantilism, not metaphorical excessive commercializing or automatic duplicate of the separately archived doctrine noun. Pin explicitly mercantil plus -ismo, established canonical mercantil from mercante, ultimately earlier Latin mercari from merx. Historical period naming lexical specialization preserves same first formative.'),
9982:('fund',(0,),('native-suffix:profession:-ista','-ista'),'Exact regional participant in the main scheduled sporting event. Pinned source explicitly fondo plus -ista and gives a source citation for this exact noun reading; same frozen article distinct from innkeeper fonda and same formative as already documented long-distance fondista, without treating their meanings alike.'),
}
URL={282129:'https://dem.colmex.mx/ver/mercantilismo',9982:'https://es.wiktionary.org/wiki/fondista'}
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
base={k:B.archive(n) for k,n in {'nasc':7966,'mor':935,'vert':12518,'merc':7095,'fund':4624}.items()}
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
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher=URL.get(i,'https://dle.rae.es/'+d['word']))
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
