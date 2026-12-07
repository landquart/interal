import unittest,math
from decisive_evidence import requirements
class TestDecisive(unittest.TestCase):
 def test_exact_strict_threshold(self):
  cfg={'a':{'category':'web'}};ipm={'a':[0,None]};r=requirements(cfg,ipm,50)[0];self.assertAlmostEqual(r['strict_sum_IPM_below'],math.sqrt(301)-1)
 def test_two_sources_sum(self):
  cfg={'a':{'category':'web'},'b':{'category':'web'}};r=requirements(cfg,{'a':[1,1],'b':[0,None]},50)[0];self.assertAlmostEqual(r['strict_sum_variable_IPM_below'],2*(math.sqrt(301)-1)-1)
 def test_not_possible(self):self.assertEqual(requirements({'a':{'category':'web'}},{'a':[300,None]},40),[])
 def test_equal_floor_no_certification(self):self.assertEqual(requirements({'a':{'category':'web'}},{'a':[300,None]},100),[])
 def test_already_strict(self):self.assertEqual(requirements({'a':{'category':'web'}},{'a':[0,1]},50),[])
if __name__=='__main__':unittest.main()
