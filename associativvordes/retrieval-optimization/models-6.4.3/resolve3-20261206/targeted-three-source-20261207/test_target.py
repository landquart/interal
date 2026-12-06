import unittest
from ru_target import micros,alpha,DEN,POSMAP
from slr_target import inflections
from audit import expected,fcalc
from resolve_head_ipm import rank_update
class Tests(unittest.TestCase):
 def test_rounding(self):self.assertEqual(micros(1),6538)
 def test_rounding_integer(self):self.assertEqual(micros(DEN),10**12)
 def test_alpha(self):self.assertTrue(alpha('модель'));self.assertFalse(alpha('модель-1'))
 def test_fixed_adverb(self):self.assertEqual(inflections({'pos':'adv','word':'claramente','senses':[{'glosses':['clearly']}]}),{'claramente'})
 def test_noun_plural(self):self.assertEqual(inflections({'pos':'noun','word':'casa','senses':[{'glosses':['house']}],'forms':[{'form':'casas','tags':['plural']}]}),{'casa','casas'})
 def test_noun_missing_plural(self):self.assertIsNone(inflections({'pos':'noun','word':'casa','senses':[{'glosses':['house']}]}))
 def test_exclude_noninflection(self):self.assertIsNone(inflections({'pos':'adv','word':'claro','senses':[{'glosses':['clear']}],'forms':[{'form':'claramente','tags':['alternative']}]}))
 def test_verb_held(self):self.assertIsNone(inflections({'pos':'verb','word':'hacer','senses':[{'glosses':['do']}]}))
 def test_truncation_not_zero(self):self.assertEqual(expected({'source':'es/test','prior_IPM':[0,None],'normalizer':1000000,'forms':['a'],'word':'a','head':{'es':{},'en':{}},'raw_buckets':[],'approved_form_buckets':[]}),[0,100.0])
 def test_category_average_then_score(self):self.assertAlmostEqual(fcalc({'a':[0,0],'b':[300,300]},{'a':{'category':'web'},'b':{'category':'web'}})[0],100*__import__('math').log10(151)/__import__('math').log10(301))
 def test_equal_frequency_not_resolved(self):
  r={'documented_representative':None,'possible_documented_representatives':['a','b'],'documented_candidates':[{'lexeme':'a'},{'lexeme':'b'}]}
  q,_,_=rank_update(r,{'a':([1,1],True),'b':([1,1],True)});self.assertIsNone(q['documented_representative'])
if __name__=='__main__':unittest.main()
