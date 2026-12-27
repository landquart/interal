import unittest
from standardize_root_position import choose
from fractions import Fraction as F
V=['i','e'];D={'i':{'i':'0','e':'1'},'e':{'i':'1','e':'0'},'x':{'i':'.5','e':'.5'}};G={'a':'A','b':'B'}
def L(l,k,n,s):
 return {'l':l,'lemma':k,'IPM':n,'pronunciations':[{'id':str(i),'segment':x} for i,x in enumerate(s)],'source':'test'}
class Test(unittest.TestCase):
 def test_missing_is_not_zero(self):
  r=choose(V,[L('a','1',{'x':2,'y':None},'i'),L('a','2',{'x':1},'e'),L('b','3',{'x':None},'e')],G,D);self.assertEqual(r['lemma_means'],{'a:1':'2','a:2':'1'});self.assertEqual(r['score']['i'],'2/3')
 def test_mean_not_size(self):
  r=choose(V,[L('a','1',{'small':1,'huge':3},'i'),L('a','2',{'x':1},'e')],G,D);self.assertEqual(r['lemma_means']['a:1'],'2')
 def test_language_weight_and_aux(self):
  r=choose(V,[L('a','1',{'x':100},'i'),L('a','2',{'x':100},'e'),L('b','3',{'x':.01},'e')],G,D);self.assertEqual(r['score'],{'i':'1/2','e':'3/2'})
 def test_split_multiple_pronunciations(self):
  r=choose(V,[L('a','1',{'x':4},'ie'),L('a','2',{'x':2},'i')],G,D);self.assertEqual(r['score']['i'],'2/3')
 def test_equal_distance(self):
  r=choose(V,[L('a','1',{'x':4},'x'),L('a','2',{'x':2},'e')],G,D);self.assertEqual(r['score']['e'],'2/3')
 def test_group_only_as_tie(self):
  z=[L('a','1',{'x':1},'e'),L('b','2',{'x':1},'i')];r=choose(V,z,G,D,{'e':['A','B'],'i':['B','B']},dict(segment='i',documented_scope_ref='w'));self.assertEqual((r['winner'],r['stage']),('e','greatest_group_count'))
 def test_source_only_as_tie(self):
  z=[L('a','1',{'x':1},'e'),L('b','2',{'x':1},'i')];r=choose(V,z,G,D,{'e':['A'],'i':['B']},dict(segment='i',documented_scope_ref='w'));self.assertEqual(r['winner'],'i')
 def test_source_cannot_overrule(self):
  r=choose(V,[L('a','1',{'x':1},'e')],G,D,{'e':[],'i':['A','B']},dict(segment='i',documented_scope_ref='w'));self.assertEqual(r['winner'],'e')
 def test_zero_only_language_no_vote(self):
  r=choose(V,[L('a','1',{'x':0},'e'),L('b','2',{'x':1},'i')],G,D);self.assertEqual(r['active_languages'],1)
 def test_duplicated_lemma_is_not_another_vote(self):
  with self.assertRaises(ValueError):choose(V,[L('a','1',{'x':2},'e'),L('a','1',{'z':3},'e')],G,D)
 def test_no_fake_historical_winner(self):
  with self.assertRaises(ValueError):choose(V,[L('a','1',{'x':1},'e'),L('b','2',{'x':1},'i')],G,D,{'e':['A'],'i':['B']})
