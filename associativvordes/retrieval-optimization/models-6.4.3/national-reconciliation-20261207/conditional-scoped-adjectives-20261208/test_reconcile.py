import unittest
from reconcile import eligible
from resolve import equation, rank_safe, scope_ok, valid_pos
class Test(unittest.TestCase):
 def setUp(self):
  self.a=['edition',4,0,'h','a']; self.b=['edition',4,1,'h','b']
  self.p=dict(model='target',source=self.a)
  self.q=dict(model='target',source=self.b)
  self.bounds=dict(live=['old'],secondary=['old'],archived=[],every_primary_source=[self.a,self.b])
  self.e=dict(target='target',live=['old'],archived=[])
 def test_word_level_rank_move_requires_every_source(self):
  self.assertTrue(eligible([('a',self.p,self.bounds),('b',self.q,self.bounds)],self.e))
  self.assertFalse(eligible([('a',self.p,self.bounds)],self.e))
  self.assertFalse(eligible([('a',self.p,self.bounds),('b',self.p,self.bounds)],self.e))
  self.assertFalse(eligible([('a',self.p,self.bounds),('b',self.q|{'model':'other'},self.bounds)],self.e))
  self.assertFalse(eligible([('a',self.p,self.bounds),('b',self.q,self.bounds|{'secondary':['wrong']})],self.e))
 def test_exact_attachments_only(self):
  self.assertTrue(equation('From corruptor + -ess.','-ess','corruptor','suffix'))
  self.assertIsNone(equation('From corrupter + -ess.','-ess','corruptor','suffix'))
  self.assertTrue(equation('From access + way.','way','access','compound'))
  self.assertIsNone(equation('From way + access.','way','access','compound'))
  self.assertIsNone(equation('From photo- + conversio.','photo-','conversion','prefix'))
 def test_scoped_cross_pos(self):
  self.assertTrue(valid_pos('noun','adj','multi-','sensor'))
  self.assertFalse(valid_pos('noun','verb','multi-','sensor'))
  self.assertFalse(valid_pos('noun','adj','multi-','unreviewed'))
  self.assertFalse(valid_pos('adj','noun','anti-','rejection'))
 def test_mirror_missing_or_prior_role_is_held(self):
  self.assertFalse(rank_safe([('target',[])],[],[],'target'))
  s={'source':self.a,'status':'undecided','holds':[]}
  q={'slots':[s],'supplementary_slots':[],'all_prior_source_roles':[{'role':'protected'}]}
  self.assertFalse(scope_ok(q,{'slot':s,'prior_roles':[]},False))
if __name__=='__main__':unittest.main()
