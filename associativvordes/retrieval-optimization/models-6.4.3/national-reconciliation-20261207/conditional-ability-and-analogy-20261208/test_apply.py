import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_named_ability_path_with_exact_adj_bridge(self):
  self.assertTrue(exact_attachment('recognizability','recognizable','-ability','From recognize + -ability.'))
  self.assertFalse(exact_attachment('recognizability','recognition','-ability','From recognize + -ability.'))
 def test_outer_context_does_not_remove_the_earlier_head(self):
  self.assertTrue(exact_attachment('antidictionary','dictionary','anti-','From anti- + dictionary.'))
  self.assertTrue(exact_attachment('bioaccessible','accessible','bio-','From bio- + accessible.'))
