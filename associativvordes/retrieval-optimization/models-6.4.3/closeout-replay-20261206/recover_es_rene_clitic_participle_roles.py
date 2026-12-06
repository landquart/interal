from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';q=Path(sys.argv[1]); b=Batch(q)
p=list(map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')))
src={
898890:('et11:family:ren','rene',(0,),'Exact archaic Spanish kidney noun; frozen recipient entry says directly from Latin ren (no first lexical formative), historical García de Diego and Nebrija corroborate the root.'),
62143:('et11:family:cogn','conocido',(0,),'Exact ordinary adjectival reading “which is known”, not famous or acquaintance. Frozen source separates all three; DLE identifies the head’s origin as the participle of conocer, not an independent lexical suffix in this unchanged meaning.'),
998828:('et11:family:pon','ponerla',(0,),'Exact enfranchised slang sense; pinned article identifies an enclitic verb, with -la the third-person grammatical object pronoun, not a derivational suffix. Slang history treats it as a fixed idiomatic expression, which need not change its word-formation status.'),
}
z=source(T/'es.gz',set(src),pin)
by={h:i for i,(j,r,k) in z.items() for h in (r,k)}
out=[]
for x in p:
 if x['language']!='es' or not x['scope'].startswith('s642:'):continue
 id=x['scope']
 if x['protected'] or id not in b.p:continue
 for lo in x['exact_article_loci']:
  i=by.get(lo[3])
  if i is None:continue
  fam,word,senses,why=src[i]
  if x['family']!=fam or x['word']!=word or lo[4] not in senses:continue
  j,h,k=z[i];y=j['senses'][lo[4]];d=json.loads(b.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
  assert lo in d['source_loci'] and lo[3] in (h,k) and j['word']==d['word'] and j['pos']==d['pos']
  assert y['glosses'] and not (y.get('form_of') or y.get('alt_of'))
  if word=='donar':
   assert d['archive_scope_lineage']=={'no_automatic_transfer':True,'prior_family':'et11:family:da','prior_membership_id':I(3443)}
  out.append(dict(scope=id,lexeme=d['lexeme_id'],sense=d['sense_id'],exact_locus=lo,family=d['family'],source_edition_sha256=pin,source_line=i,
   raw_sha256=h,trimmed_sha256=k,publisher={'rene':'https://apps2.rae.es/BRAE_DB_PDF/TOMO_XLII/CLXVI/GarciadeDiego_203_244.pdf#page=1','conocido':'https://dle.rae.es/conocido','ponerla':'https://es.wiktionary.org/wiki/ponerla'}[word],native_gloss=y['glosses'],stated_etymology=why,
   diagnostic_role={'rene':'inherited_base_no_lexical_first_formative','conocido':'ordinary_grammatical_participle_no_lexical_first_formative','ponerla':'idiomatic_enclitic_grammatical_object_no_lexical_first_formative'}[word],
   preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate confirmed; not acted here'))
assert len({x['scope'] for x in out})==len(out)==3
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[2]).write_bytes(blob);print(len(out),H(blob))
