import unittest
from resolve import equation,has_crossref,valid_pos
class Scope(unittest.TestCase):
 def test_does_not_substitute_the_noun_for_verb_or_adjective(self):
  self.assertEqual(equation('From osmo- + regulate.','osmo-','regulate','prefix'),'From osmo- + regulate.')
  self.assertIsNone(equation('From osmo- + regulation.','osmo-','regulate','prefix'))
  self.assertFalse(valid_pos('noun','verb','osmo-','regulation'))
  self.assertFalse(valid_pos('noun','adj','osmo-','regulation'))
 def test_scope_keeps_exact_non_crossreference_slot(self):
  s=[dict(glosses=['a physical process'],alt_of=None,form_of=None),dict(glosses=['see other'],alt_of=[{'word':'other'}],form_of=None)]
  self.assertFalse(has_crossref(s,0))
  self.assertTrue(has_crossref(s,1))
  self.assertTrue(has_crossref(s,None))
if __name__=='__main__':unittest.main()
