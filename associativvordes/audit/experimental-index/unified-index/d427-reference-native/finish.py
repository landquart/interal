"""Finish the D427 research snapshot without modifying D423 or its decisions."""
from pathlib import Path
import sqlite3,json,sys,hashlib
def finish(p):
 d=sqlite3.connect(p);d.execute('begin');d.execute('alter table prior_same_spelling_check rename to old_fk_retarget')
 old=d.execute("select sql from sqlite_master where name='old_fk_retarget'").fetchone()[0]
 d.execute(old.replace('"old_fk_retarget"','prior_same_spelling_check').replace('references reviewed_derivative_route(membership_id)','references entry(id)'))
 d.execute('insert into prior_same_spelling_check select * from old_fk_retarget')
 assert d.execute('select * from old_fk_retarget except select * from prior_same_spelling_check').fetchall()==[]
 d.execute('drop table old_fk_retarget')
 d.execute('create table source_independence_note(family text references family,language text,first_id text references entry,second_id text references entry,independent_pair integer check(independent_pair=0),source text,page integer,primary key(family,language,first_id,second_id)) without rowid')
 ids=tuple(d.execute("select m.family,m.language,e.id,e.word from entry e join model m on m.id=e.model where m.family='et11:family:inter' and m.language='en' and e.word in ('interaction','interactive') order by e.word"))
 assert ids==(('et11:family:inter','en','et11:membership:330','interaction'),('et11:family:inter','en','et11:membership:345','interactive'))
 d.execute('insert into source_independence_note values(?,?,?,?,0,?,29)',(*ids[0][:3],ids[1][2],'libfile_7cf59cd316b481919a9d056a6c68f8a5'))
 assert not d.execute('pragma foreign_key_check').fetchall()
 d.commit();d.close()
 print(hashlib.file_digest(open(p,'rb'),'sha256').hexdigest())
if __name__=='__main__':finish(sys.argv[1])
