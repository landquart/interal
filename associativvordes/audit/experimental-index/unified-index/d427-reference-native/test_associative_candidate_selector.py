import unittest,copy
from associative_candidate_selector import *
def deriv():return dict(id='w',national_lexeme_ref='d',etymology_ref='e',preserved_base_ref='m',relation_of_meanings_ref='r',same_meaning=False)
def yes(pos):return dict(ref='doc',same_root_form=True,no_extra_lexical_affix=True,exact_primary_meaning=True,right_pos=True,frequency=dict(mode='scope_bounds',ref='corpus',lower=TH[pos]))
def country(s):
 c=dict(required_pos=['n'],pos_applicability_ref='dictionary',operands={'n':{'options':[yes('n')]}},derivatives=[])
 if s in 'DRX':c['operands']['n']={'options':[],'alternatives_exhausted_ref':'documented other base; qualified alternatives checked'}
 if s=='D':c['derivatives']=[deriv()]
 if s=='X':c['exhaustive_no_derivative_ref']='attested exhaustive non-support'
 if s=='U':c['operands']={}
 return c
def case(s):return dict(target='t',boundary={'state':'pass','proof':'morph'},countries={l:country(v) for l,v in zip(LANGS,s)})
class Tests(unittest.TestCase):
 def test_ordinary(self):self.assertEqual(select(case('DDDFFF'))['status'],'ordinary')
 def test_hybrid(self):self.assertEqual(select(case('FFFFDU'))['status'],'hybrid')
 def test_six_full(self):self.assertEqual(select(case('FFFFFF'))['status'],'not_associative_on_current_complete_evidence')
 def test_five_full_sixth_missing(self):self.assertEqual(select(case('FFFFFU'))['status'],'insufficient_evidence')
 def test_five_full_exhausted(self):self.assertEqual(select(case('FFFFFX'))['status'],'not_associative_on_current_complete_evidence')
 def test_five_full_sixth_await_derivative(self):self.assertEqual(select(case('FFFFFR'))['status'],'insufficient_evidence')
 def test_no_full_derivative_search(self):
  q=case('FFDDUU');q['countries']['en']['derivatives']=[deriv()];self.assertEqual(select(q)['nonfull_with_derivative'],2);self.assertIn(('en','skip_derivatives'),select(q)['actions'])
 def test_no_unknown_derivative_search(self):
  q=case('DDUUUU');q['countries']['fr']['derivatives']=[deriv()];self.assertEqual(select(q)['status'],'insufficient_evidence')
 def test_meaning_may_differ(self):self.assertTrue(valid_derivative(deriv()))
 def test_false_etymology(self):
  q=case('DDDFFF');q['countries']['en']['derivatives'][0].pop('etymology_ref');self.assertNotEqual(select(q)['status'],'ordinary')
 def test_noun_only_and_two_pos(self):
  c=country('F');self.assertEqual(primary(c)[0],'full');c['required_pos']=['n','v'];self.assertEqual(primary(c)[0],'unknown');c['operands']['v']={'options':[yes('v')]};self.assertEqual(primary(c)[0],'full')
 def test_derived_noun(self):
  c=country('F');c['required_pos']=['n','v'];c['operands']['v']={'options':[yes('v')]};c['operands']['n']['options'][0]['no_extra_lexical_affix']=False;c['operands']['n']['alternatives_exhausted_ref']='audited';self.assertEqual(primary(c)[0],'nonfull')
 def test_no_zero(self):self.assertEqual(frequency('n','missing','x'),'unknown')
 def test_cutoffs(self):
  self.assertEqual(frequency('n','lemma_ceiling','source',ipm=2.999),'fail');self.assertEqual(frequency('v','lemma_ceiling','source',ipm=.499),'fail');self.assertEqual(frequency('n','lemma_ceiling','source',ipm=3),'unknown')
 def test_wilson_not_point(self):
  self.assertEqual(frequency('n','sample','x',ipm=4,k=3,n=4,upper=4),'unknown');self.assertEqual(frequency('v','sample','x',ipm=4,k=96,n=96,upper=4),'pass')
 def test_partial_frame_not_failure(self):self.assertEqual(frequency('n','sample','x',ipm=1,k=0,n=96),'unknown')
 def test_early_blocks(self):
  for typ in (1,3):
   q=case('DDDDDD');q['earlier_type']={'type':typ,'exact_scope_ref':'verified'};self.assertEqual(select(q)['status'],'earlier_type_'+str(typ))
 def test_affix_needs_two_proofs(self):
  q=case('DDDDDD');q['boundary']={'state':'proved_affixed','attested_segmentation':'lexicon'};self.assertEqual(select(q)['status'],'verify_root_and_earlier_types');q['boundary']['inventory_ref']='Interal §80';self.assertEqual(select(q)['status'],'not_an_independent_root')
 def test_violates_six(self):
  q=case('FFFFFF');del q['countries']['es']
  with self.assertRaises(ValueError):select(q)
 def test_ambiguity_certificate(self):
  q=case('FFFFFF');q['countries']['en']['validated_national_certificate']={'state':'nonfull','ref':'x','target':'t'}
  with self.assertRaises(ValueError):select(q)
 def test_frequency_from_another_meaning_leaves_primary_open(self):
  q=case('FFFFDU')
  q['countries']['en']['operands']['n']['options'][0]['frequency']['target']='homonym'
  result=select(q)
  self.assertEqual(result['status'],'insufficient_evidence')
  self.assertEqual(result['countries']['en']['operands'],{'n':'unknown'})
 def test_derivative_from_another_language_cannot_complete_profile(self):
  q=case('DDDFFF')
  q['countries']['en']['derivatives'][0].update(lang='de')
  result=select(q)
  self.assertEqual(result['status'],'insufficient_evidence')
  self.assertIn(('en','verify_national_derivatives'),result['actions'])
 def test_exhaustion_for_another_meaning_cannot_exclude_primarity(self):
  q=case('DDDFFF')
  q['countries']['en']['operands']['n']['target']='homonym'
  self.assertEqual(select(q)['countries']['en']['state'],'primary_unknown')
 def test_primary_member_from_another_meaning_cannot_supply_a_vote(self):
  q=case('FFFFDU')
  q['countries']['en']['operands']['n']['options'][0]['primary_member']={'scope':'another'}
  self.assertEqual(select(q)['full'],3)
 def test_earlier_type_from_another_meaning_cannot_veto(self):
  q=case('DDDFFF')
  q['earlier_type']={'type':3,'target':'unrelated meaning','exact_scope_ref':'verified'}
  self.assertEqual(select(q)['status'],'ordinary')
if __name__=='__main__':unittest.main()
