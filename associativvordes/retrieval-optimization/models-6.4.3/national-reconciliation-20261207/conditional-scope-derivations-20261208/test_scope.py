import unittest
from resolve import equation,valid_pos
from reconcile import eligible
class Scope(unittest.TestCase):
 def test_later_suffix_only_for_exact_audited_route(self):
  self.assertEqual(equation('From alternating + -ly.','-ly','alternate','adverb_after_grammatical_link'),'From alternating + -ly.')
  self.assertIsNone(equation('From alternate + -ly.','-ly','alternate','adverb_after_grammatical_link'))
  self.assertFalse(valid_pos('adj','adv','-ly','other'))
 def test_component_not_composition(self):
  self.assertTrue(valid_pos('noun','adj','tri-','component'))
  self.assertFalse(valid_pos('noun','adj','tri-','composition'))
  self.assertIsNone(equation('From tri- + composition.','tri-','component','prefix'))
 def test_never_move_rank_if_other_scope_open(self):
  s0=['edition',4,0,'h','s0'];s1=['edition',4,1,'h','s1']
  exp={'target':'A','live':['B'],'archived':[]}
  h=dict(live=['B'],secondary=['B'],archived=[],every_primary_source=[s0,s1])
  p=[(str(i),dict(model='A',source=s),h)for i,s in enumerate([s0,s1])]
  self.assertTrue(eligible(p,exp))
  self.assertFalse(eligible(p[:1],exp))
  self.assertFalse(eligible(p[:1]*2,exp))
  self.assertFalse(eligible([(p[0][0],p[0][1],h|{'secondary':['C']}),p[1]],exp))
if __name__=='__main__':unittest.main()
