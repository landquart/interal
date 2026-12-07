import json,sqlite3,tempfile,unittest
from pathlib import Path
from prioritize_exact_legacy_origin_envelopes import plan
class Rebuild(unittest.TestCase):
 def case(self,persist,duplicate=False,unmapped=False):
  m='stage643:model:mock:en:test';ref=None
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
  index=Path(t.name)/'fixture.sqlite'
  with sqlite3.connect(index) as db:
   db.executescript('''create table model(id text,language text,payload text);
       create table stage643_prior_frontier_bound(model text,ordinal int,rank_table text,payload text);
       create table stage643_model_rank(model text,payload text);
       create table stage643_current_recorded_pool(model text,rank_table text,payload text);''')
   z=[dict(word='first',upper_F=100),dict(word='alternate',upper_F=70)]
   if unmapped:z.append(dict(upper_F=95))
   db.execute('insert into model values(?,?,?)',(m,'en',json.dumps({'prior_frontier':{'outside_open':z}})))
   v=['outside_open',ref,50]
   new=[v]+([v] if duplicate else [])
   old=[['outside_open',ref,100]]
   if persist:
    db.execute('insert into stage643_prior_frontier_bound values(?,?,?,?)',(m,0,'stage643_model_rank',json.dumps({
       'prior':old[0],'reconciled':v,'origin_candidates':[dict(origin_model=m,ordinal=0,word='first',upper=50)]})))
   db.execute('insert into stage643_model_rank values(?,?)',(m,json.dumps({'open_prior_competitors':new,'prior_frontier_original_competitors':old})))
   db.execute('insert into stage643_current_recorded_pool values(?,?,?)',(m,'stage643_model_rank',
      json.dumps(dict(language='en',recorded_competitors=[['prior:outside_open',ref,50,50]]*len(new),representative_F_lower=50))))
  r,s=plan(index,'less')
  self.assertEqual(len(r),1)
  self.assertTrue(r[0]['eligible_overlap'])  # Equality does not settle ranking.
  self.assertTrue(r[0]['no_rank_mutation'])
  return r[0]
 def test_verified_original_narrows_one_as_source_locator_only(self):
  r=self.case(True)
  self.assertEqual(r['literal_names'],['first'])
  self.assertEqual(r['shape'],'single_literal_only_source_check_required')
 def test_duplicate_current_shape_cannot_borrow_one_old_origin_proof(self):
  r=self.case(True,duplicate=True)
  self.assertEqual(r['literal_names'],['alternate','first'])
  self.assertEqual(r['shape'],'multiple_literal_origins_keep_joint')
  self.assertEqual(r['exact_pool_ordinals'],[0,1])
 def test_unmapped_raw_origin_kept_open(self):
  r=self.case(False,unmapped=True)
  self.assertEqual(r['shape'],'missing_literal_origin_open')
if __name__=='__main__':unittest.main()
