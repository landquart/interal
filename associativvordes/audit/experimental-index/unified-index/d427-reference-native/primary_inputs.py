"""Documented POS/reading inputs attached to candidate families; NOT counted as established primaries."""
from family_primary import digest,sid
import sqlite3,json,zlib,sys
R=(('de','atom','Atom',3344,0),('en','test','test',11376,3),('de','test','Test',5450,0),('de','test','testen',11655,0),('fr','test','test',1516,0),('fr','test','tester',10361,0),('es','test','test',1367,1),('es','test','testear',274796,0),('it','test','test',987,0),('it','test','testare',17197,0),('ru','test','тест',17367,0),('ru','test','тестировать',234329,0))
def apply(p):
 assert digest(p)=='d10cbe651adf87c7a444795b63dba12988ac48275ffa4aca5ab48c964c3dcac3';d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('begin')
 for l,f,w,ln,si in R:
  pos,blk,idx=d.execute('select pos,blk,idx from rg_article_'+l+' where w=? and line=?',(w,ln)).fetchone();ss=json.loads(zlib.decompress(d.execute('select b from rg_block_'+l+' where id=?',(blk,)).fetchone()[0]))[idx][0];s=ss[si][1];assert s and ss[si][0]==si
  fid='method:p28:'+f
  d.execute("insert into history(id,family,language,lexeme,word,pos,sense,role,disposition) values(?,?,?,?,?,?,?,'primary_candidate','verify_form_exact_equivalence_and_POS_sense_frequency')",('method:primary-candidate:'+sid(fid,l,s),fid,l,'source-lexeme:'+sid(l,w,ln),w,pos,s))
 d.execute("create view family_primary_candidates as select family,language,id,lexeme,word,pos,sense,disposition from history where role='primary_candidate'")
 assert d.execute("select count(*) from family_primary_candidates").fetchone()==(18,)
 assert d.execute("select count(*) from family_readings where is_primary=1").fetchone()==(150,)
 assert d.execute("select count(*) from membership_register where kind='primary_candidate'").fetchone()==(0,)
 assert d.execute("select count(*) from entry").fetchone()==(8210,)
 assert not d.execute('pragma foreign_key_check').fetchall();d.commit();print(digest(p))
if __name__=='__main__':apply(sys.argv[1])
