import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_agent_suffix_follows_whole_earlier_verb(self):
  self.assertTrue(exact_attachment('intervenor','intervene','-or','From intervene + -or.'))
  self.assertFalse(exact_attachment('intervenor','inter','-or','From intervene + -or.'))
