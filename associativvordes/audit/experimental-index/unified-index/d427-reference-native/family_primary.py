"""D427 r2. Add verified primary roles to the native family catalogue, not to a derivational model."""
import json,sqlite3,hashlib,os,sys
from pathlib import Path
BASE='21a4813683a179984d452432d36f65f849371fd73db41698d54d7e898dfd137c'
PUBLIC='b3dda52e13ca7078bfc768c4e3ed95c4d182ac5ba4bd7e2c7a8890b3b50e356a'
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sid(*v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def apply(p,pub):
 assert digest(p)==BASE and digest(pub)==PUBLIC
 d=sqlite3.connect(Path(p).resolve().as_uri(),uri=True);d.row_factory=sqlite3.Row;d.execute('pragma foreign_keys=on');d.execute("attach ? as pinned",(Path(pub).resolve().as_uri()+'?mode=ro&immutable=1',))
 d.execute('begin')
 # history already has role, external POS/sense, membership and lexeme IDs. Existing historical roles do not change.
 originals=lambda name:d.execute("select sql from sqlite_master where name=?",(name,)).fetchone()[0]
 cat=originals('catalogue');fl=originals('family_language');rv=originals('reviewed_derivative_route')
 d.execute('create table member_attestation(member text primary key, source text not null, source_key text not null, source_sha text not null, source_parent text, parent_sense text, word_pos text not null, assigned_role text not null)')
 d.execute('create table primary_operand_scope(member text not null, family text references family,language text,scope text,part text, primary key(member,family,language,scope,part)) without rowid')
 # role-specific lexical IDs denote only this established reading, not identity with another homonymous lemma.
 for r in d.execute("select * from pinned.primary_record where evidence='supported' order by id").fetchall():
  k,l,w,pos,f=r['id'],r['lang'],r['word'],r['pos'],r['family'];sc,=json.loads(r['proof_scope']);assert sc and d.execute('select 1 from family where id=?',(f,)).fetchone()
  mid='primary:'+k;lex='primary-lexeme:'+k
  d.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,old_model,disposition,source_row) values(?,?,?,?,?,?,?,null,'primary',null,'verified_primary_scope',null)",(mid,f,l,lex,w,pos,sc))
  d.execute("insert into member_attestation values(?,?,?,?,?,?,?,?)",(mid,'D426/current_primary_v2',k,PUBLIC,None,None,pos,'primary'))
 for x in d.execute('select * from pinned.national_chain order by family,language,scope'):
  for pos,(k,s,src) in json.loads(x['operands']).items():
   mid='primary:'+str(k);r=d.execute("select family,language,pos,sense from history where id=? and role='primary'",(mid,)).fetchone()
   assert r and tuple(r)==(x['family'],x['language'],pos,s)
   d.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,x['family'],x['language'],x['scope'],pos))
 # Suffix after an intact, explicitly traced non-bare parent cannot replace its first significant formative.
 for rr in d.execute("select * from d425_reading where status='confirmed_scoped_derivative' order by family,lang,word").fetchall():
  e=json.loads(rr['evidence']);p0=d.execute('select e.*,m.family,m.language from entry e join model m on m.id=e.model where e.id=?',(e['protected'],)).fetchone()
  if not p0 or not p0['chain'] or not p0['first_component']:continue
  if not p0['chain'].lstrip().startswith('['):continue
  old=json.loads(p0['chain']);w=rr['word'];suf=e['suffix'];base=e['base']
  if len(old)<2 or old[-1]!=base or p0['word']!=base or not suf.startswith('-') or w!=base+suf[1:]:continue
  assert (p0['family'],p0['language'],p0['sense'])==(rr['family'],rr['lang'],e['protected_sense'])
  if d.execute('select 1 from entry e join model m on m.id=e.model where e.word=? and e.sense=? and m.family=? and m.language=?',(w,rr['sense'],rr['family'],rr['lang'])).fetchone():continue
  mid='D425:binding:'+sid(rr['family'],rr['lang'],rr['sense']);lex='source-lexeme:'+sid(rr['lang'],rr['word'],rr['sense'])
  d.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(mid,p0['model'],lex,rr['sense'],w,None,'D425:scoped_derivative',p0['model'],p0['first_component'],json.dumps(old+[w],ensure_ascii=False)))
  d.execute('insert into member_attestation values(?,?,?,?,?,?,?,?)',(mid,'D425:scoped_derivative',rr['sense'],hashlib.sha256(rr['evidence'].encode()).hexdigest(),p0['id'],p0['sense'],e['pos'],'binding'))
 d.execute('drop view catalogue');d.execute(cat+" union all select family,language,null,word,lexeme,sense,id,gloss,'primary' from history where role='primary'")
 d.execute('drop view family_language');fl=fl.replace('coalesce(bases,0) bases','coalesce(bases,0) bases, (select count(*) from history h where h.role=\'primary\' and h.family=f.id and h.language=l) primaries');d.execute(fl)
 d.execute('drop view reviewed_derivative_route');d.execute(rv+" where not exists(select 1 from member_attestation a where a.member=e.id)")
 d.execute("""create view family_readings as select c.family,f.form,f.target,c.language,c.word,c.lexeme,c.sense,c.id,c.kind,c.model,e.first_component,e.chain, a.source,a.source_key, a.word_pos,case when c.kind='primary' then 1 else 0 end is_primary,case when c.kind='primary' then (select json_group_array(scope) from primary_operand_scope p where p.member=c.id) else null end confirmed_full_scopes from catalogue c join family f on f.id=c.family left join entry e on e.id=c.id left join member_attestation a on a.member=c.id""")
 assert d.execute("select count(*) from membership_register where kind='primary' and active=1 and model is null").fetchone()[0]==150
 assert d.execute("select count(*) from reviewed_derivative_route").fetchone()[0]==8188
 assert d.execute("select count(distinct family||'|'||language||'|'||scope) from primary_operand_scope").fetchone()[0]==36
 assert not d.execute('pragma foreign_key_check').fetchall()
 d.commit();print(dict(d.execute('select assigned_role,count(*) from member_attestation group by 1').fetchall()),digest(p))
if __name__=='__main__':apply(*sys.argv[1:])
