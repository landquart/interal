from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';q=Path(sys.argv[1]); b=Batch(q)
p=list(map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')))
src={
2078:('et11:family:anim','alma',(0,),'Exact psychological or metaphysical soul of person/animal; DLE alma¹ from Latin anima, same direct inherited head as the frozen slot, with sound change but not lexical derivation. Existing fixed membership is not altered by this diagnostic.'),
78338:('et11:family:grat','grado',(0,),'Exact preference/will/taste grado² from Latin gratus as per both DLE and frozen source, not homograph degree grado¹ from gradus. Neither exact source asserts a distinct overt lexical formative; preserve inherited role and do not infer further transfers.'),
703504:('et11:family:grad','grada',(4,),'Exact maritime slipway of stonework, DLE grada¹ sense 4 cites grado¹ as base. Pinned dictionary expressly calls -a the flexional feminine marker; the specialized use is new meaning, not by itself a proof of an independent morphological formative. Do not copy separate grades or the homologous harrow from crates.'),
107325:('et11:family:neg','negarse',(0,),'Exact specialized pronominal sense of refusing to receive a home visitor by pretending absent, independently confirmed DLE negar sense 3b; -se is explicitly grammatical with no other lexical formative. Not a refusal noun or other modern uses.'),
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
   raw_sha256=h,trimmed_sha256=k,publisher='https://dle.rae.es/'+('negar' if word=='negarse' else word),native_gloss=y['glosses'],stated_etymology=why,
   diagnostic_role={'alma':'inherited_base_no_lexical_first_formative','grado':'inherited_base_no_overt_lexical_first_formative','grada':'lexical_reading_on_grammatical_gender_no_lexical_first_formative','negarse':'lexical_reading_with_grammatical_reflexive_no_lexical_first_formative'}[word],
   preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate confirmed; not acted here'))
assert len({x['scope'] for x in out})==len(out)==4
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[2]).write_bytes(blob);print(len(out),H(blob))
