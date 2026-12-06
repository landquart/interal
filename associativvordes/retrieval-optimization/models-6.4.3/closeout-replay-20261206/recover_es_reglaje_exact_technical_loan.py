"""One exact mechanics reglaje loan: original ES scholarship and recipient source agreement."""
from recover import Batch, P, I, source, F, H, C
from pathlib import Path
import json
import sys
src,native,out=map(Path,sys.argv[1:])
b=Batch(src)
i='s642:membership:73ec909fc2013f9b9acf2bae5105311b9e4c5988c905536869ebf7d1325bf53e'
x=b.p[i]
j,h,tr=source(native,{995796},'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1')[995796]
assert j['word']=='reglaje' and j['pos']=='noun' and j['senses'][2]['glosses']==['Reajuste que se hace de las piezas de un mecanismo para mantenerlo en perfecto funcionamiento.']
r=json.loads(b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0])
assert r['source_loci']==[['es','206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1',995796,h,2]]
assert x['authority']=='fixed_642_intake' and not x['protected'] and r['lexeme_id']==x['lexeme']
assert not b.b.execute("select 1 from owner_decision o join owner_entry a on a.id=o.entry_id where o.status='excluded' and a.language='es' and a.word='reglaje'").fetchone()
for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
    assert not b.c.execute(sql,(i,)).fetchone()
model,payload=b.c.execute("select b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?",(I(217),)).fetchone()
assert model==P+'regul:fr:native-suffix:denominal-verb:-er' and json.loads(payload)['documented_first_component']=='-er'
lo,hi=b.c.execute("select F_lower,F_upper from ipm_lexeme where id=?",(r['lexeme_id'],)).fetchone()
refs=["https://www.cilengua.es/sites/cilengua.es/files/page/docs/agullo_repertorio_de_galicis_mos_cd_libro_y_glosario.pdf#page=1978",
      "https://dle.rae.es/reglaje","https://www.cnrtl.fr/etymologie/r%C3%A9glage",
      "https://www.cnrtl.fr/etymologie/r%C3%A9gler","https://www.dictionnaire-academie.fr/article/A9R1334"]
b.out.append(dict(x,scope=i,lexeme=x['lexeme'],sense=r['sense_id'],documented_model=P+'regul:es:french-pivot:regler',
  documented_first_component='-er',first_component_proven=True,authority='reviewed_exact_recipient_reuse_v1',
  development_only=True,frequency_transferred=False,membership_changed=False,frequency_F=[lo,hi],
  exact_identity_payload_sha256=H(C(r).encode()),
  proof=dict(publisher=refs[0],documentary_locators=refs,earliest_witness_scope=I(217),witness_payload_sha256=H(C(json.loads(payload)).encode()),
    exact_authorized_scope_locus=r['source_loci'][0],exact_reading=j['senses'][2]['glosses'][0],
    reason="Agulló Albuixech, published in the Institute for Language History repertory, p. 1890, separates the exact mechanics gallicism reglaje from native regulaje and cites dated recipient examples. The earlier analysis of the mechanics sense records it already in early twentieth-century Ingeniería. French TLFi and Académie place mechanical réglage under French régler and the latter is denominal from règle. This explicitly documented borrowing is stronger than the unscoped frozen direct spelling hypothesis, and does not imply extending the finding to paper, layout, or any separate regional meaning.")))
b.write(out,1)
