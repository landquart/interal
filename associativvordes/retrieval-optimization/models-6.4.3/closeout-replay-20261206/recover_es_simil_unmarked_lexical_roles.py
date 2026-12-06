"""Preserve three exact simile readings without inventing a marked formative."""
from recover import *
from zipfile import ZipFile
q,handoff,out=map(Path,sys.argv[1:]); b=Batch(q)
pin='1d4dd4be6ec974066f2e53e61fb59d6c99e4a2caa5e4b61b87294958f25039a2'
assert F(handoff)==pin
packed=ZipFile(handoff).read('stage642-model-frequency-handoff.jsonl.gz')
frozen={r['id']:r for r in map(json.loads,gzip.decompress(packed).splitlines())}
expected={
 (1,0):('adj','Semejante, parecido a otro; que tiene características en común con otra cosa.','inherited_base_no_lexical_first_formative'),
 (2,0):('noun','Comparación, semejanza entre dos cosas; característica o aspecto símil₁.','lexical_reading_on_substantivized_base_no_marked_formative'),
 (2,1):('noun','Figura retórica en que una cosa se compara con otra expresamente, para dar una idea viva y eficaz de una de ellas.','lexical_reading_on_substantivized_base_no_marked_formative')}
rows=[]
for i,x in b.p.items():
    if (x['family'],x['word'],x['language'])!=('et11:family:simil','símil','es') or not i.startswith('s642:'):continue
    z=frozen[i];cur=json.loads(b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0]); assert cur=={k:v for k,v in z.items() if k!='gloss'}
    a,=z['source_loci']; pos,gloss,role=expected[a[2],a[-1]]
    assert z['gloss']==gloss and z['pos']==pos and not z['production'] and not x['protected']
    assert not b.b.execute("select 1 from owner_decision o join owner_entry e on e.id=o.entry_id where o.status='excluded' and e.language='es' and e.word='símil'").fetchone()
    reason=('RAE gives Latin similis for this head and fixes the distinct adjectival comparison and nominal comparison/rhetoric readings. The Latin neuter simile was already substantivized as a comparison. No independently added lexical formative after the family element simil- is attested here; this does not remove lexicalized word senses or decide the methodological role gate.')
    rows.append(dict(scope=i,lexeme=z['lexeme_id'],sense=z['sense_id'],exact_locus=a,family=z['family'],native_gloss=gloss,
     publisher='https://dle.rae.es/símil',source_data=['https://www.alatius.com/ls/index.php?l=similem','https://dle.rae.es/símil'],
     stated_etymology=reason,intake_handoff_sha256=pin,exact_identity_payload_sha256=H(C(cur).encode()),
     diagnostic_role=role,preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological role gate confirmed; not acted here'))
assert len(rows)==3
raw=gzip.compress(''.join(C(x)+'\n' for x in sorted(rows,key=lambda y:y['scope'])).encode(),mtime=0); out.write_bytes(raw);print(len(rows),H(raw))
