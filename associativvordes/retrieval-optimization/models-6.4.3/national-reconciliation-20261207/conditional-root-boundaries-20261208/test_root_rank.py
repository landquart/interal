import unittest
from root_rank import covers_exact_readings
class ScopeCheck(unittest.TestCase):
 def setUp(self):
  self.a={'source':['edition',100,0,'sha','noun1'],'glosses':['a']}
  self.b={'source':['edition',100,1,'sha','noun2'],'glosses':['b']}
 def test_rank_requires_all_exact_readings(self):
  self.assertFalse(covers_exact_readings([self.a],[self.a,self.b]))
  self.assertTrue(covers_exact_readings([self.b,self.a],[self.a,self.b]))
 def test_same_id_with_different_gloss_or_duplicate_never_accepted(self):
  self.assertFalse(covers_exact_readings([self.a|{'glosses':['x']}],[self.a]))
  self.assertFalse(covers_exact_readings([self.a,self.a],[self.a,self.a]))
  self.assertFalse(covers_exact_readings([],[]))
if __name__=='__main__':unittest.main()
