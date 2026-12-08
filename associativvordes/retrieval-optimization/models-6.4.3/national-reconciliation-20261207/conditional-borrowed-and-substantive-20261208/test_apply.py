import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_source_pointer_requires_exact_early_noun(self):
  self.assertTrue(exact_attachment('altruist','altruism','-iste','See altruism.'))
  self.assertFalse(exact_attachment('altruist','alter','-iste','See altruism.'))
 def test_specialized_similar_head(self):
  self.assertTrue(exact_attachment('biosimilar','similar','bio-','From bio- + similar.'))
