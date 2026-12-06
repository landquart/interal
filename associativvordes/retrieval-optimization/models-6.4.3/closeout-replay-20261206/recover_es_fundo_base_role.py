from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';q=Path(sys.argv[1]); b=Batch(q)
z=source(T/'es.gz',{8917},pin)[8917]; j,h,k=z
assert j['word']=='fundo' and j['pos']=='noun' and j['etymology_texts']
out=[]
for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')):
 if (x['family'],x['word'],x['language'])!=('et11:family:fund','fundo','es'):continue
 id=x['scope']; assert x['membership_admitted_to_experiment'] and not x['protected'] and id in b.p
 d=json.loads(b.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
 lo,=x['exact_article_loci']; assert lo in d['source_loci'] and lo[3] in (h,k)
 y=j['senses'][lo[4]]; assert y['glosses'] and not (y.get('form_of') or y.get('alt_of'))
 out.append(dict(scope=id,lexeme=d['lexeme_id'],sense=d['sense_id'],exact_locus=lo,family=d['family'],source_edition_sha256=pin,source_line=8917,
  raw_sha256=h,trimmed_sha256=k,publisher='https://dle.rae.es/fundo',native_gloss=y['glosses'],stated_etymology='Latin fundus directly inherited/borrowed as fundo per RAE, same estate/plot reading, without independently attested lexical first formative; not coincident first-person verbal grammar form or rare adjective.',
  diagnostic_role='inherited_base_no_lexical_first_formative',preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate confirmed; not acted here'))
assert len(out)==2
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[2]).write_bytes(blob);print(len(out),H(blob))
