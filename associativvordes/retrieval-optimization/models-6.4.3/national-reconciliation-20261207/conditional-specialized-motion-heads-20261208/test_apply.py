import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_both_specialized_motion_heads(self):
  self.assertTrue(exact_attachment('cytomotive','motive','cyto-','From cyto- + motive.'))
  self.assertTrue(exact_attachment('electromotive','motive','electro-','From electro- + motive.'))
 def test_refuse_shift_in_exact_head(self):
  self.assertFalse(exact_attachment('electromotive','motion','electro-','From electro- + motive.'))
