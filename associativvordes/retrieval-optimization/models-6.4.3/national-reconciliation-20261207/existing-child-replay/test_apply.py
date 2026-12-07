import importlib.util
import unittest
from pathlib import Path
from base_fixture import Split, O, N, classify, old_tool
from apply import *
class Existing(unittest.TestCase):
 def setUp(self):
  b=Split();b.setUp()
  self.c=b.c
  self.b=b
  k=old_tool();p=dict(schema=k.SCHEMA,lanes={'cond':[b.jobs[0]],'less':[]})
  k.execute(self.c,p,'cond','5'*64,classify)
  for t in RANK:
   r=json.loads(one(self.c,f'select payload from {t} where model=?',(N,))[0])
   r['open_external_competitors']=[['same\tnoun',72],['same\tadj',71]]
   q=classify(r,{('en','same'):{'F_upper':66}},{})
   q['recorded_competitors'][0][-1]=45
   self.c.execute(f'update {t} set payload=? where model=?',(canon(r),N))
   self.c.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(q),N,t))
  self.c.commit()
 def job(self,i):
  x=self.b.jobs[i].copy()
  x.update(same_first_formative_documented=True,target_anchor_scope='m0',target_anchor_sense='s0',
    target_anchor_membership_sha256=sha(one(self.c,"select payload from membership where id='m0'")[0]))
  for side,m in [('old',O),('target',N)]:
   x[f'expected_{side}_rank_sha256']={t:sha(one(self.c,f'select payload from {t} where model=?',(m,))[0]) for t in RANK}
   x[f'expected_{side}_pool_sha256']={t:sha(one(self.c,'select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t))[0])for t in RANK}
  return x
 def runjob(self,xs):
  return execute(self.c,dict(schema=SCHEMA,lanes={'cond':xs,'less':[]}), 'cond','a'*64,classify)
 def pool(self,n):
  return json.loads(one(self.c,'select payload from stage643_current_recorded_pool where model=? and rank_table=?',(n,RANK[0]))[0])
 def check_bad(self,xs,reason):
  before=list(self.c.iterdump())
  with self.assertRaisesRegex(ValueError,reason):self.runjob(xs)
  self.assertEqual(list(self.c.iterdump()),before)
 def test_1_child_prior_siblings_and_caps_affirmatively_preserved(self):
  old=self.pool(O);new=self.pool(N)
  oldled=list(self.c.execute(f'select * from {LEDGER}'));oldr=list(self.c.execute(f'select * from {ROUTES}'))
  m0=one(self.c,"select payload from membership where id='m0'")
  got=self.runjob([self.job(1)])
  self.assertEqual(self.pool(O)['recorded_competitors'],old['recorded_competitors'])
  self.assertEqual(self.pool(N)['recorded_competitors'],new['recorded_competitors'])
  self.assertIsNone(self.pool(N)['strict_recorded_representative'])
  self.assertEqual(got['model_changes'],dict(added=0,archived=0,survived=1,touched_existing_children=1))
  self.assertEqual(got['historical_exact_routes'],2)
  self.assertEqual(list(self.c.execute(f'select * from {LEDGER}')),oldled);self.assertEqual(list(self.c.execute(f'select * from {ROUTES}')),oldr)
  self.assertEqual(one(self.c,"select payload from membership where id='m0'"),m0)
  event=json.loads(one(self.c,f'select payload from {V2_LEDGER}')[0]);self.assertEqual(event['existing_child_preimages'][N]['original_membership_payloads']['m0'],m0[0])
 def test_2_vacate_old_only_preserves_target_caps(self):
  n=self.pool(N); got=self.runjob([self.job(1),self.job(2)])
  self.assertEqual(got['model_changes']['archived'],1)
  self.assertEqual(self.pool(N)['recorded_competitors'],n['recorded_competitors'])
  self.assertIsNone(self.c.execute('select 1 from model where id=?',(O,)).fetchone())
 def test_3_target_anchor_guard(self):
  self.check_bad([dict(self.job(1),target_anchor_sense='contrary')],'same-formative child anchor drift')
 def test_4_old_owner_scope_move_guard(self):
  self.check_bad([self.job(0)],'scope already owner-routed')
 def test_5_original_child_cap_guard(self):
  x=self.job(1);x['expected_target_pool_sha256'][RANK[0]]='0'*64
  self.check_bad([x],'target pool checksum mismatch')
 def test_6_dont_change_target_suspension(self):
  self.c.execute("insert into suspended_experimental_binding values ('hold',?)",(N,));self.c.commit()
  self.runjob([self.job(1)])
  self.assertEqual(self.c.execute("select scope from suspended_experimental_binding where model_id=?",(N,)).fetchall(),[('hold',)])
if __name__=='__main__':unittest.main(defaultTest='Existing')
