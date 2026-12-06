"""Rebind exact historically attested title and caretaker readings; preserve separate senses."""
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
 t+'114e1a407aee13e5d9ff62f1c354ee08ff29394b4840afc2bbc943aacac9df07':
   ('ten','tenencia','Cargo u oficio de teniente.','noun',1,'native-suffix:deverbal_action:-encia','-encia',
    t+'a4db62b60cb2ec44f8fc2abbc6167109bccd915c775c81bc9bba36a3a93c6e6e',
    ('https://lalengua.es/d/autoridades/tenencia','https://lalengua.es/d/echegaray/tenencia','https://dle.rae.es/tenencia'),
    'Autoridades separately attests title/office and possession, under one word. Echegaray gives tener as etymon after listing the distinct title. The article gloss labels the office, not a derivational direction from teniente. This supports the same -encia but distinct archived legal reading.'),
 t+'be4eb81a90e2f2b8e43310512b71661d5bfbb82659d45c895f0a1bb747a55225':
   ('ten','tenencia','Cargo u oficio de tenente.','noun',2,'native-suffix:deverbal_action:-encia','-encia',
    t+'a4db62b60cb2ec44f8fc2abbc6167109bccd915c775c81bc9bba36a3a93c6e6e',
    ('https://ceclmdigital.uclm.es/high.raw?attachment=0000314152.pdf&id=0000314152&name=00000001.original.pdf#page=188',
     'https://lalengua.es/d/autoridades/tenencia','https://lalengua.es/d/echegaray/tenencia'),
    'Exact historical tenente official of a town or fortified castle attested with tenencia by the historical study of primary records. Autoridades cites alcaides with tenencias; Echegaray independently etymologizes the distinct office reading from tener. Exact role meaning, not applying possession frequency.'),
 t+'d1db1decb88d4544f717ac0336b4bc3a4f5b86c4ddff5dec4c9c6415b9fdb849':
   ('pend','pindonga','Mujer aficionada a salir y divertirse.','noun',0,'native-suffix:derogatory_person:-onga','-onga',None,
    ('https://dle.rae.es/pindonga','https://temporalweb.asale.org/diccionario-estudiante/pindonga','https://www.fbbva.es/diccionario/?lema=pindonga'),
    'Exact colloquial woman who goes out for amusement, confirmed by student academy and Seco. Academy DLE documents derivation on pender with influence of pingo; frozen native source supplies -onga. Different from Argentine de segunda marca adjective.'),
 t+'ec6108308c6042ed2a8a0b52fb408de3577bfac2ea79f013dc6354ed0aaa7e8b':
   ('pend','pensador','Variante de piensador.','noun',0,'latin-pivot:penso','penso_iterative_verb',I(8855),
    ('https://dle.rae.es/pensador','https://dle.rae.es/piensador','https://dle.rae.es/pienso','https://dle.rae.es/pensar',
     'https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?dictionary=ls&inputType=lemma&language=lat&outputFormat=html&outputType=dictFull&query=penso'),
    'The frozen pointer leads to the farm caretaker, separately attested as pensador sense 3 and piensador. Both the noun pienso for feed and the corresponding verb pensar to feed converge on Latin pensare (DLE) from pendo (Lewis–Short), prior to agent naming. Never transfer evidence for thinker.'),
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
