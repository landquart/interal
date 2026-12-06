"""Resolve one exact Spanish modelar occurrence with convergent Italian and Spanish native evidence."""
from recover import *
from zipfile import ZipFile
q,es,handoff,out=map(Path,sys.argv[1:]); b=Batch(q)
pines='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
hpin='1d4dd4be6ec974066f2e53e61fb59d6c99e4a2caa5e4b61b87294958f25039a2'
assert F(handoff)==hpin
hdata=ZipFile(handoff).read('stage642-model-frequency-handoff.jsonl.gz')
fixed={z['id']:z for z in map(json.loads,gzip.decompress(hdata).splitlines())}
t='s642:membership:'
spec={
 t+'54d7e3abb04bd4f9af5cd30833a4016e75a50e93f9a66f11e74e871430ba6f02':
   ('mod','modelar','to model','verb',0,'latin-pivot:modulus','-ulus',I(7659),
    ('https://dle.rae.es/modelar','https://dle.rae.es/modelo','https://www.treccani.it/vocabolario/modellare/','https://www.treccani.it/vocabolario/modello/','https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/modo.html'),
    'Exact transitive model, not fashion model noun. DLE derives from modelo and derives the latter from Italian modello, Vulgar Latin modellus on modulus. Corominas allows borrowing Italian modellare (possibly via French); Treccani explicitly derives it from modello, the same earlier Latin modulus. First -ulus in either route.'),
}
j,h,tr=source(es,{54050},pines)[54050]
for i,(fam,w,g,pos,slot,key,component,parent,docs,reason) in spec.items():
    d=fixed[i]; x=b.p[i]; row=json.loads(b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0])
    assert row=={k:v for k,v in d.items() if k!='gloss'} and d['gloss']==g and d['pos']==pos and not d['production']
    assert x['authority']=='fixed_642_intake' and not x['protected'] and (x['family'],x['word'],x['lexeme'],x['language'])==('et11:family:'+fam,w,d['lexeme_id'],'es')
    e,=d['source_loci']; assert e[-1]==slot
    for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
        assert not b.c.execute(sql,(i,)).fetchone()
    assert not b.b.execute("select 1 from owner_decision o join owner_entry a on a.id=o.entry_id where o.status='excluded' and a.language=? and a.word=?",('es',w)).fetchone()
    mid=P+fam+':es:'+key
    proof=dict(exact_authorized_scope_locus=e,exact_gloss=g,publisher=docs[0],source_documents=list(docs),
               reason=reason,later_intake_handoff_sha256=hpin,later_intake_row_sha256=H(C(d).encode()),later_decision_id=d['decision_id'])
    if w=='pindonga':
        assert e[:3]==['es',pines,54050] and e[3] in (h,tr) and j['senses'][0]['glosses']==[g] and j['word']==w and j['pos']==pos
        proof.update(raw_sha256=h,trimmed_raw_sha256=tr,stated_etymology=j['etymology_texts'])
    if parent:
        pm=b.c.execute('select b.model_id,m.family,m.language,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(parent,)).fetchone()
        assert pm[:3]==(mid,x['family'],'es') and json.loads(pm[3])['documented_first_component']==component
        proof.update(witness_scope=parent,witness_payload_sha256=H(C(json.loads(pm[3])).encode()))
    freq=b.c.execute('select word,language,F_lower,F_upper from ipm_lexeme where id=?',(d['lexeme_id'],)).fetchone()
    assert freq[:2]==(w,'es')
    b.out.append(dict(x,scope=i,lexeme=d['lexeme_id'],sense=d['sense_id'],documented_model=mid,documented_first_component=component,
      first_component_proven=True,authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,
      membership_changed=False,frequency_F=list(freq[2:]),exact_identity_payload_sha256=H(C(row).encode()),proof=proof))
b.write(out,len(spec))
