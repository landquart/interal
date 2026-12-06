"""One exact adjective scope; no spread to the relational reading or inherited noun."""
from recover import Batch, P, source, H, C
from pathlib import Path
import json
import sys
src,native,out=map(Path,sys.argv[1:])
b=Batch(src)
i='s642:membership:db76b6d21f12a9d5cf9f8941c8c3a6a65b86f5d83a6707c9eb31899444934666'
x=b.p[i]
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
j,h,tr=source(native,{892993},pin)[892993]
assert (j['lang_code'],j['word'],j['pos'])==('es','panero','adj')
assert j['senses'][1]['glosses']==['Que es adicto al pan.']
r=json.loads(b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0])
frozen=['es',pin,892993,'84f72c6f23f18e93bc13a9e071e77d645fcced086dce7099f7e26fbd58dc4ce2',1]
assert frozen[3] in (h,tr) and r['source_loci']==[frozen]
assert x['authority']=='fixed_642_intake' and not x['protected'] and r['lexeme_id']==x['lexeme'] and x['family']=='et11:family:pan'
assert not b.b.execute("select 1 from owner_decision o join owner_entry a on a.id=o.entry_id where o.status='excluded' and a.language='es' and a.word='panero'").fetchone()
for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
    assert not b.c.execute(sql,(i,)).fetchone()
lo,hi=b.c.execute("select F_lower,F_upper from ipm_lexeme where id=?",(r['lexeme_id'],)).fetchone()
refs=["https://zaguan.unizar.es/record/118240/files/TESIS-2022-166.pdf#page=304","https://dle.rae.es/panero"]
b.out.append(dict(x,scope=i,lexeme=x['lexeme'],sense=r['sense_id'],documented_model=P+'pan:es:native-suffix:food-preference-adjective:-ero',
  documented_first_component='-ero',first_component_proven=True,authority='reviewed_exact_recipient_reuse_v1',
  development_only=True,frequency_transferred=False,membership_changed=False,frequency_F=[lo,hi],
  exact_identity_payload_sha256=H(C(r).encode()),
  proof=dict(publisher=refs[0],documentary_locators=refs,exact_authorized_scope_locus=frozen,exact_reading=j['senses'][1]['glosses'][0],raw_sha256=h,trimmed_raw_sha256=tr,
    reason="M. A. Lax Cacho, Universidad de Zaragoza, identifies native Spanish suffix -ero derivatives from the names of foods and records panero in the exact human meaning liking/eating much bread. RAE 24 separately verifies that adjective under panero2 and places the inherited Latin panarium under the separate masculine noun panero1, so that etymology must not be copied from the mixed frozen article to this adjective. The generic relational adjective is not included in this packet.")))
b.write(out,1)
