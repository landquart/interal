import unittest
from chain_search import closure,key,typed
class Chain(unittest.TestCase):
 def test_no_depth_limit_and_cycles(self):
  graph={n:[(n+1,n)] for n in range(100)};graph[100]=[(0,100)]
  out=closure(graph,[0]);self.assertEqual(len(out),101);self.assertEqual(out[100],(99,99,100))
 def test_no_reverse_inference(self):self.assertEqual(set(closure({0:[(1,0)]},[1])),{1})
 def test_language_scope(self):self.assertNotEqual(key('de','gift'),key('en','gift'));self.assertNotEqual(key('de','Gift'),key('de','gift'))
 def test_untyped_rejected(self):self.assertIsNone(typed(['regnum','regnum']));self.assertEqual(typed(['aperio','aperire#aperire (Latein)']),('la','aperire'))
 def test_seed_deterministic(self):self.assertEqual(closure({0:[(2,0)],1:[(2,1)]},[1,0]),closure({0:[(2,0)],1:[(2,1)]},[0,1]))
if __name__=='__main__':unittest.main()
