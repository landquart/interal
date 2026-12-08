import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_historical_outer_prefix(self):
  self.assertTrue(exact_attachment('inexistence','existence','in-','From in- + existence.'))
  self.assertTrue(exact_attachment('antiremoval','removal','anti-','From anti- + removal.'))
 def test_already_formed_head_not_bare_verb(self):
  self.assertFalse(exact_attachment('inexistence','exist','in-','From in- + existence.'))
  self.assertFalse(exact_attachment('antiremoval','remove','anti-','From anti- + removal.'))
