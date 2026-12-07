#!/usr/bin/env python3
"""Seal OCU and STRUCT later developments using three independently matched former models."""
import gzip,hashlib,itertools,json,sqlite3,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
P=Path(__file__).resolve().parent
S={'extraocular':('135','129','English native extra + independently borrowed and lexicalized ocular; exact outside-the-eyes adjective. No inference about the visually detectable ocular sense.'),
'periocular':('137','129','English native peri + independently borrowed and lexicalized ocular; exact around-the-eyeball adjective. No influence on a separate ocular noun/optical device.'),
'infrastructure':('11287','11272','Physical or institutional foundation exact noun. Oxford explicitly loans French infrastructure, and the French Academy names infra + structure with older TLFi technical and figurative base uses. The independently lexical French noun structure comes from Latin structura. The current model anchor is a later English verb from the same structural noun, not the semantic or grammatical parent of infrastructure. Keep the two scopes, but their earlier lexical -ura formative is identical.')}
J=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
H=lambda b:hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
PS={
'ox-ocular':('5e87f4572cb57f014deb29f584bd6e7da39ca9ff77e92e4c61da986f4d02e687','https://www.oxfordlearnersdictionaries.com/definition/english/ocular'),
'ox-infrastructure':('389faca4d204f919a67b0e592d127ece0dd4de5b559fd454994eacf7cd32fab4','https://www.oxfordlearnersdictionaries.com/definition/english/infrastructure'),
'tlfi-infrastructure':('6aa71220cd6c10e27e46378d796cb090e76d7c66e094c219af5d754efc5d7a0b','https://www.cnrtl.fr/etymologie/infrastructure'),
'tlfi-structure':('fcd1d99d2ca0cfc02129f8c6653b3947d6da6c691073c19170d6f1d64eb5933d','https://www.cnrtl.fr/etymologie/structure')}
def run(f,l):
 x0=hashlib.file_digest(Path(f).open('rb'),'sha256').hexdigest()
 r=json.loads((root/f'active-handoff-v140/{l}/{l}-receipt.json').read_text())
 assert x0==r['database_sha256']
 cand={x['word']:x for x in map(json.loads,gzip.open(root/'v140-exact-serial-parent-next/exact-serial-parent-next-lookups.jsonl.gz','rb'))if x['lane']==l and x['word']in S}
 assert set(cand)==set(S)
 b={n:(P/'raw'/f'{n}.html').read_bytes() for n in PS}
 assert all(H(b[n])==v[0]for n,v in PS.items())
 assert b'late Latin' in b['ox-ocular'] and b'ocularis'in b['ox-ocular'] and b'relating to the eyes' in b['ox-ocular'] and b'from French' in b['ox-infrastructure'] and b'XIXe si' in b['tlfi-infrastructure'] and b'structura' in b['tlfi-structure']
 c=sqlite3.connect(Path(f).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 T=('stage643_model_rank','stage643_working_rank')
 def rank(m):
  return {t:H(c.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0])for t in T}
 def pool(m):
  return {t:H(c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0])for t in T}
 def scope(s):
  key=f'et11:membership:{s}'
  r,=c.execute('select m.id,m.sense_id,m.lexeme_id,m.payload,b.model_id,b.F_lower,b.F_upper,b.typed_frequency from membership m join binding b on m.id=b.membership_id where m.id=?',(key,)).fetchall()
  assert c.execute('select 1 from suspended_experimental_binding where scope=?',(key,)).fetchone()is None
  return r
 layers=[]; rows=[]
 for w,(s,t,why) in S.items():
  a,i,p,m,old,lo,hi,typed=scope(s);b,j,q,n,new,*_=scope(t);raw=cand[w]
  assert raw['exact_source']==dict(scope=a,sense=i,model=old) and raw['exact_target']==dict(scope=b,sense=j,model=new)and raw['source_row_F']==[lo,hi]
  assert json.loads(n)['documented_model']==new
  assert [k['stable_model']for k in json.loads(n)['evidence_locators']]==[new]
  if w=='infrastructure':
   assert json.loads(n)['gloss']=='To give structure to; to arrange.'
   names=('ox-infrastructure','tlfi-infrastructure','tlfi-structure')
  else:
   assert json.loads(n)['gloss']=='Of, or relating to the eye, or the sense of sight'
   names=('ox-ocular',)
  proof=dict(raw,reason=why,exact_approved_anchor_payload_sha256=H(n),bibliographic_body_hashes={k:dict(url=PS[k][1],sha256=PS[k][0])for k in names},
   earlier_formative_not_exact_parent_value_equation=True,no_frequency_or_membership_mutation=True)
  rows.append(proof)
  layers.append(dict(scope=a,lexeme=p,sense=i,word=w,language='en',old_model=old,new_model=new,
    expected_F=[lo,hi],expected_typed_frequency=bool(typed),proof_sha256=H(J(proof)),same_first_formative_documented=True,
    branch=new.split(':',4)[-1],
    expected_membership_sha256=H(m),target_anchor_scope=b,target_anchor_sense=j,target_anchor_membership_sha256=H(n),
    expected_old_rank_sha256=rank(old),expected_old_pool_sha256=pool(old),expected_target_rank_sha256=rank(new),expected_target_pool_sha256=pool(new)))
  assert not any(json.loads(c.execute('select payload from '+z+' where model=?',(t0,)).fetchone()[0])['global_certified']for t0 in [old,new]for z in T)
 (P/f'{l}-exact-existing-route-proofs.jsonl').write_text(''.join(J(x)+'\n'for x in rows))
 (P/f'{l}-exact-existing-route-plan.json').write_text(J(dict(lane=l,database_sha256=x0,rows=layers))+'\n')
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
