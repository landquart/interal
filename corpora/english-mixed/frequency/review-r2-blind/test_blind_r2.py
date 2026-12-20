#!/usr/bin/env python3
"""Unit tests for metric mechanics (no corpus input, model output or labels)."""
from collections import Counter
import unittest
from score_blind_r2 import categorical,decisions,identity_checks,kind,nlemma,summary

class Scoring(unittest.TestCase):
 def test_equal_parts(self):
  gold=((0,1,'f','PRON'),(1,3,'be','AUX'))
  ok,err=categorical(gold,gold)
  self.assertEqual(ok['exact_word_span'],2)
  self.assertEqual(ok['all_joint_at_opportunity'],1)
  self.assertFalse(err)
 def test_overspans_count_as_boundary_failure_and_distinguish_lemma_UPOS(self):
  gold=((0,1,'f','PRON'),(1,3,'be','AUX'))
  bad=((-1,1,'f','PRON'),(1,3,'be','VERB'))
  ok,err=categorical(gold,bad)
  self.assertEqual(err,{'boundary':1,'upos_only':1})
  self.assertEqual(ok['exact_opportunity_segmentation'],0)
  self.assertEqual(ok['lemma'],1)
  self.assertEqual(ok['upos'],0)
 def test_spurious_extra_span_does_not_get_full_opportunity_credit(self):
  g=((0,1,'f','PRON'),)
  ok,err=categorical(g,g+((1,2,'be','AUX'),))
  self.assertEqual(ok['joint'],1);self.assertEqual(ok['all_joint_at_opportunity'],0)
 def test_four_way_pair(self):
  gold=((0,1,'f','PRON'),(1,3,'be','AUX'))
  p1=((0,1,'f','DET'),(1,3,'be','AUX'))
  p2=((0,1,'f','PRON'),(1,3,'do','AUX'))
  c=Counter(drawn_opportunities=2,resolved_opportunities=1,majority_reference_words=2)
  decisions(gold,p1,p2,c);z=summary(c)['metrics']
  self.assertEqual(z['lemma']['paired_counts']['R1_only'],1)
  self.assertEqual(z['upos']['paired_counts']['R2_only'],1)
  self.assertEqual(z['joint']['paired_counts']['both_correct'],0)
  self.assertEqual(z['all_joint_at_opportunity']['R2_unresolved_adverse_and_favorable_percent_over_all_drawn'],[0,50])
 def test_patches_document_vs_overlap(self):
  sel={'a':{'doc_id':'q','absolute_preliminary_word':[10,20],'genre':'blog'}}
  pp=[dict(document='q',start=20,end=23),dict(document='q',start=12,end=15)]
  z=identity_checks(sel,sel,pp,{'other':{'t'}})
  self.assertEqual(z['patches_with_exact_or_overlapping_addresses_on_sample'],1)
  self.assertEqual(z['number_of_R2_patched_documents_in_model_sample'],1)
 def test_string_normalization(self):
  self.assertEqual(nlemma('   It’S '),"it's")
  self.assertEqual(nlemma('cafe\u0301'),'café')
if __name__=='__main__':unittest.main()
