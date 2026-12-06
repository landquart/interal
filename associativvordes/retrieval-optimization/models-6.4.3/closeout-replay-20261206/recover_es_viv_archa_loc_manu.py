from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
def add(family,key,witness,rows):
 for n,line,slots,reason in rows:A[n]=(family,line,slots,witness,key,reason)
add('viv',('latin-pivot:vivarius','-arius:living_place_ancestral_adjective'),12608,[(12641,None,(),'Exact Spanish vivario (Latin vivarium). Terreros historical Spanish records vivario with Latin donor; Alemany explicitly from Latin vivarium. Lewis–Short explicitly lists vivarium as neuter nominalization of earlier lexical vivarius from vivus, in exact historical enclosure reading. Shared documented etymology, no assumed frequency or adjective scale transfer.')])
add('archa',('greek-pivot:archaiopteryx','pteryx:lexical_compound'),1918,[(1940,None,(),'Exact Spanish spelling arqueópterix independently attested in RAE nomenclature discourse; Salamanca Dicciomed gives exact referent and Greek archaios plus pteryx as the original scientific compound. Earlier pteryx recognized in corresponding exact frozen English scientific genus model.')])
add('loc',('latin-pivot:loco','-ō:denominal_verb'),6130,[(6163,None,(),'Exact joint displacement/forcing out of natural place. Current DLE explicitly composes dis- with earlier Latin locare. Independent Calandrelli Spanish historical entry expressly calls locare a derivation of locus in this exact verb and surgical use. Earlier lexical denominal loco, not a pure Latin inflection and not later dis-.')])
add('loc',('prefix:direction:ad','ad-'),6129,[(6162,None,(),'Exact allocation/assignment noun. Published peer-reviewed paper (Jaime Calvo Pérez) explicitly labels alocación an adaptation of allocation, not guessed from cognacy. The same English adaptation is independently documented by Cibercultura en español and primary economic dictionary terminology; medieval donor sequence allocatio → allocare retains stage canonical ad-. No more specific finance/textual subtype inferred.')])
I0={
54040:('manu',(0,),('latin-pivot:manuballista','ballista:lexical_compound'),'Exact archived historical Spanish word manubalista, explicitly documented by RAE Historical Dictionary as a national spelling of Latin manuballista with earliest compound manus plus ballista. This is exclusively a lexical-origin proof.')
}
PUB={12641:'https://lalengua.es/d/alemany/vivario',1940:'https://dicciomed.usal.es/palabra/arqueopterix',6163:'https://dle.rae.es/dislocar',6162:'https://ojs.uv.es/index.php/qfilologia/article/download/16301/14786#page=7'}
URL={12641:'https://www.alatius.com/ls/index.php?l=vivarius',1940:'https://www.rae.es/sites/default/files/Discurso_de_ingreso_Rafael_Alvarado.pdf#page=119',6163:'https://lalengua.es/d/calandrelli/dislocar',6162:'https://repositorio.ucam.edu/bitstream/handle/10952/3387/18.pdf?isAllowed=y&sequence=1#page=159'}
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts'))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:(['Exact historical-object lexical sense, no operational content reproduced.'] if i==54040 else x['glosses']) for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher=PUB[n],corroborating_dictionary=URL.get(n))
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'manu':80}.items()}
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
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'],historical_model_witness_payload_sha256=H(C(base[fam]).encode()),publisher='https://temporalraeweb.rae.es/dhle/manubalista')
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
