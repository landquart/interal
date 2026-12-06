import gzip,json,sqlite3,tempfile,unittest
from pathlib import Path
from auto_ipm_rank import run,sha,canon,rank,recalc,observe,score,gzwrite
class TestAuto(unittest.TestCase):
 def test_rank_strict(self):
  self.assertEqual(rank({'a':[20,30],'b':[5,19]})['representative_in_bound_pool'],'a')
 def test_rank_overlap_and_tie(self):
  for pool in ({'a':[20,30],'b':[5,20]},{'a':[20,20],'b':[20,20]}):
   self.assertIsNone(rank(pool)['representative_in_bound_pool']);self.assertEqual(rank(pool)['possible_representatives'],['a','b'])
 def test_categories(self):
  cfg={'s':{'category':'subtitles'},'t':{'category':'subtitles'},'n':{'category':'normative'}}
  f,c=recalc(cfg,{'s':[10,10],'t':[30,30],'n':[100,100]});self.assertAlmostEqual(f[0],(score(20)+score(100))/2);self.assertEqual(f[0],f[1]);self.assertEqual(c['subtitles']['mean_IPM'],[20,20])
 def test_missing_and_homonyms(self):
  self.assertEqual(observe({'coverage':'full'},'a',[])['IPM'],[0,0]);self.assertEqual(observe({'coverage':'truncated','cutoffIpm':1},'a',[])['IPM'],[0,1]);self.assertEqual(observe({'coverage':'unknown'},'a',[])['IPM'],[0,None]);self.assertEqual(observe({'coverage':'full'},'a',[('1','a',5)])['IPM'],[0,5]);self.assertEqual(observe({'coverage':'full'},'a',[('1','a',5),('2','A',3)])['IPM'],[0,None])
 def test_replay(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);root=p/'sources';(root/'en').mkdir(parents=True);src=root/'en/full.json';src.write_text(canon({'1':{'alpha':100},'2':{'beta':10},'3':{'gamma':15}}))
   sid='en/full.json';lock={'id':sid,'language':'en','category':'subtitles','coverage':'full','bytes':src.stat().st_size,'records':3,'sha256':sha(src)}
   dbpath=p/'input.sqlite';db=sqlite3.connect(dbpath);db.executescript('''create table ipm_source(id text primary key,payload text);create table ipm_lexeme(id text primary key,language text,word text,F_lower real,F_upper real,payload text);create table ipm_lexeme_source(lexeme_id text,source_id text,ipm_lower real,ipm_upper real,state text,lexical_point_ipm real,evidence text,primary key(lexeme_id,source_id));create table membership(id text primary key,lexeme_id text,sense_id text,family text,language text);create table model(id text primary key,family text,language text);create table binding(membership_id text primary key,model_id text,F_lower real,F_upper real,typed_frequency int);create table owner_model_resolution(id text primary key);create table residual(id text primary key);create table direct_model_review(scope text primary key,payload text);''')
   db.execute('insert into ipm_source values(?,?)',(sid,canon({'lock':lock})));db.execute("insert into model values('m','f','en')")
   for i,w in [('a','alpha'),('b','beta'),('c','gamma'),('z','absent')]:
    v={'IPM':{sid:[0,None]},'F':[0,100],'legacy_F_constraints':[],'source_evidence':[],'conflicts':[],'typed_frequency':False};db.execute('insert into ipm_lexeme values(?,?,?,?,?,?)',(i,'en',w,0,100,canon(v)));db.execute('insert into ipm_lexeme_source values(?,?,?,?,?,?,?)',(i,sid,0,None,'source_unavailable',None,canon({'proofs':[]})));db.execute('insert into membership values(?,?,?,?,?)',('s'+i,i,'r'+i,'f','en'))
    if i!='c':db.execute('insert into binding values(?,?,?,?,?)',('s'+i,'m',0,100,0))
   prev={'scope':'sc','word':'gamma','lexeme':'c','sense':'rc','family':'f','language':'en'};db.execute('insert into direct_model_review values(?,?)',('sc',canon(prev)));db.commit();db.close()
   evidence=p/'proof.gz';gzwrite(evidence,[{'lexeme':'a','language':'en','word':'alpha','source':sid,'source_sha256':lock['sha256'],'scope':'verified_lexeme_not_sense','sense_IPM_certified':False,'evidence_id':'e','IPM':[100,100]}]);decisions=p/'dec.json';decisions.write_text(canon([{'scope':'sc','previous':prev,'lexeme':'c','sense':'rc','family':'f','language':'en','decision':{'word':'gamma','model':'new'}}]));before=sha(dbpath)
   rec=run(dbpath,before,root,p/'out',False,evidence,sha(evidence),decisions,sha(decisions));self.assertEqual(sha(dbpath),before);self.assertEqual(rec['counts']['new_verified_points'],1);self.assertEqual(rec['counts']['updated_IPM_rows'],4);self.assertEqual(rec['working_dispositions'],1)
   with sqlite3.connect(p/'out/index.sqlite') as out:
    self.assertEqual(out.execute("select ipm_lower,ipm_upper,lexical_point_ipm from ipm_lexeme_source where lexeme_id='a'").fetchone(),(100,100,100));self.assertEqual(out.execute("select ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id='b'").fetchone(),(0,10));self.assertEqual(out.execute("select ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id='z'").fetchone(),(0,0));self.assertEqual(out.execute('select count(*) from binding').fetchone()[0],3)
   rows=[json.loads(l) for l in gzip.open(p/'out/rank.jsonl.gz','rt')];self.assertEqual(rows[0]['representative_in_bound_pool'],'a');work={r['model']:r for r in map(json.loads,gzip.open(p/'out/working-rank.jsonl.gz','rt'))};self.assertEqual(work['new']['representative_in_bound_pool'],'c');self.assertFalse(work['new']['global_certified'])
   again=run(dbpath,before,root,p/'out2',False,evidence,sha(evidence),decisions,sha(decisions));self.assertEqual(rec,again)
   with self.assertRaises(ValueError):run(dbpath,'bad',root,p/'bad')
   src.unlink();missing=run(dbpath,before,root,p/'missing',True);self.assertEqual(missing['source_status'][sid],'unavailable');self.assertEqual(missing['counts'].get('updated_IPM_rows',0),0)
if __name__=='__main__':unittest.main()
