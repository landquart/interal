import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_differentiates_whole_heads(self):
  self.assertTrue(exact_attachment('denaturalization','naturalization','de-','From de- + naturalization.'))
  self.assertFalse(exact_attachment('denaturalization','natur','de-','From de- + naturalization.'))
  self.assertTrue(exact_attachment('uncreative','creative','un-','From un- + creative.'))
