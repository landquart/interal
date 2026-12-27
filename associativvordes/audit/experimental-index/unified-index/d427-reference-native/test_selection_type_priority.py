import unittest
from associative_candidate_selector import select
from test_associative_candidate_selector import case
class Priority(unittest.TestCase):
 def make(self):
  q=case('DDDDDD');q['target']='custom-sense';return q
 def test_precedence(self):
  q=self.make();r={k:{'type':k,'target':q['target'],'exact_scope_ref':'verified'} for k in (1,3,4,5)};r[4].update(community_use_ref='specific dated community source',usual_direct_borrowing_ref='dictionary/adaptation');r[5]['functional_grammatical_ref']='grammar'
  for types,expect in [([1,4,3,5],5),([1,3,4],3),([1,4],4),([1],1)]:
   q['earlier_type_evidence']=[r[k] for k in types];self.assertEqual(select(q)['status'],'earlier_type_'+str(expect))
 def test_field_not_enough(self):
  q=self.make();q['earlier_type']={'type':4,'exact_scope_ref':'technical corpus','community_use_ref':'technical corpus'};self.assertEqual(select(q)['status'],'ordinary')
 def test_literal_example(self):
  q=self.make();q['earlier_type']={'type':4,'exact_scope_ref':'illustrated meaning','methodology_explicit_example_ref':'methodology lexical classification'};self.assertEqual(select(q)['status'],'earlier_type_4')
 def test_other_sense(self):
  q=self.make();q['earlier_type']={'type':4,'target':'other-sense','exact_scope_ref':'different reading','methodology_explicit_example_ref':'owner'};self.assertEqual(select(q)['status'],'ordinary')
 def test_short_word_is_not_grammatical(self):
  q=self.make();q['earlier_type']={'type':5,'exact_scope_ref':'3 graphemes'};self.assertEqual(select(q)['status'],'ordinary')
 def test_non_root_if_no_profile(self):
  self.assertEqual(select({'non_root_kind':'preposition','non_root_ref':'normative usage'})['status'],'not_a_root_object')
