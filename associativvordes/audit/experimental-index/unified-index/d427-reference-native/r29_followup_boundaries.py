"""Append the completed four lexical boundary comparisons after R29 target routing.
Receive a recoverable SQLite, output a new SQLite; no updates to reference words."""
import hashlib,sys,sqlite3,pathlib,shutil
src,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert hashlib.file_digest(open(src,'rb'),'sha256').hexdigest()=='9e0fb78cfbd7af8b51eb81c12e7c47a53a2a60198c46bd203808ea92c410df32'
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on')
d={
'abol':('A9A0085','Compare abol- with ab- + ol-. Latin source separates ab- in aboleo, but modern abolir borrowed abolere as a whole in the legal sense; no independently established ol- with that sense or Interal ab- mechanism for this use. No grouping by letters.'),
'invit':('A9I1963','Compare invit- with in- + vit-. Modern inviter borrows invitare in the very sense of inviting. Interal in- exists, but no base vit- meaning invite or established compositional relation; speculative remote etymology does not establish a separable modern prefix.'),
'line':('A9L0804','Compare line- with lin- of linum, flax. Latin linea already designates a drawn line, borrowed with that specific meaning. A modern line or trait need not be of flax; neither the proposed current affix deriving the drawn-line sense nor a current flax family licensing that segmentation is established.'),
'pun':('A9P5077','Compare pun- with poen- of poena. The verb punire/poenire is historically denominal; the surviving span pun- adds no lexical Interal affix. Inflicting a penalty (verb) and a penalty (noun) are not interchangeable. Passing the boundary gate does not select pun- over poen-/pen-: position-by-position phonetic standardization still required if both remain candidates.')}
c.execute('create table r29_boundary_followup(family_id text primary key references family, previous_verdict text, alternative_and_evidence text not null, source_earlier text not null, modern_source text not null) without rowid')
for span,(a,why) in sorted(d.items()):
 i,old,source=c.execute('select family_id,verdict,source from root_boundary_gate where span=?',(span,)).fetchone();assert old=='hold'
 url='https://www.dictionnaire-academie.fr/article/'+a
 c.execute('insert into r29_boundary_followup values(?,?,?,?,?)',(i,old,why,source,url))
 c.execute('update root_boundary_gate set verdict=?,source=?,analysis=? where family_id=?',('pass',source+'; '+url,why,i))
assert c.execute("select span from root_boundary_gate where verdict='hold'").fetchall()==[('circul',)]
assert c.execute('select count(*) from current_boundary_eligible_family').fetchone()==(135,)
print([c.execute('select count(*) from '+t).fetchone()[0] for t in ('current_boundary_eligible_family','current_boundary_model','current_boundary_entry')],c.execute("select count(*) from history h join current_boundary_eligible_family f on f.id=h.family where role='primary'").fetchone())
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
c.commit();c.close();print('SHA256',hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest())
