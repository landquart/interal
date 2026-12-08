import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_named_head_only(self):
  self.assertTrue(exact_attachment('overactor','actor','over-','From over- + actor.'))
  self.assertFalse(exact_attachment('overactor','act','over-','From over- + actor.'))
