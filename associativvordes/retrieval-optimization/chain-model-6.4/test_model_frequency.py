import unittest
from model_frequency_audit import possible_winners
class ModelBounds(unittest.TestCase):
 def test_empty(self):self.assertEqual(possible_winners({}),([],None))
 def test_single(self):self.assertEqual(possible_winners({'x':[0,100]}),(['x'],'x'))
 def test_overlap(self):self.assertEqual(possible_winners({'a':[0,10],'b':[5,20]}),(['a','b'],None))
 def test_strict(self):self.assertEqual(possible_winners({'a':[11,12],'b':[0,10]}),(['a'],'a'))
 def test_equal_boundary(self):self.assertEqual(possible_winners({'a':[10,20],'b':[0,10]}),(['a','b'],None))
