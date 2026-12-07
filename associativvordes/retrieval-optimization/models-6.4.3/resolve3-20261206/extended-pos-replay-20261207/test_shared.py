import unittest
from shared_heads import selected,scope_matches
from apply_shared import intersect_group,common_slots
from audit_shared import vector,fscore
class Tests(unittest.TestCase):
 def setUp(self):
  self.g={'ids':['a','b'],'language':'en','word':'word','scope_loci':{'a':[{'scope':'m1','slots':[0]}],'b':[{'scope':'m2','slots':[0]}]}}
  self.cfg={'s':{'category':'subtitles'},'t':{'category':'subtitles'},'n':{'category':'normative'}}
  self.lex={i:dict(word='word',language='en',IPM={'s':[0,10],'t':[0,20],'n':[0,4]},F=[0,100],legacy_F_constraints=[],sense_IPM_certified=False) for i in 'ab'}
 def test_source_intersection(self):
  self.lex['b']['IPM']['s']=[5,5];self.lex['a']['IPM']['t']=[3,9];c,_,_,_=intersect_group(self.g,self.lex,self.cfg);self.assertEqual(c['s'],[5,5]);self.assertEqual(c['t'],[3,9])
 def test_shared_slots(self):self.assertEqual(common_slots(self.g),{0})
 def test_different_senses_held(self):
  self.g['scope_loci']['b'][0]['slots']=[1]
  with self.assertRaises(ValueError):intersect_group(self.g,self.lex,self.cfg)
 def test_conflict_held(self):
  self.lex['a']['IPM']['s']=[1,2];self.lex['b']['IPM']['s']=[3,4]
  with self.assertRaises(ValueError):intersect_group(self.g,self.lex,self.cfg)
 def test_homograph_held(self):
  self.lex['b']['word']='Word'
  with self.assertRaises(ValueError):intersect_group(self.g,self.lex,self.cfg)
 def test_sense_specific_held(self):
  self.lex['b']['sense_IPM_certified']=True
  with self.assertRaises(ValueError):intersect_group(self.g,self.lex,self.cfg)
 def test_compared_articles_are_not_selected(self):
  h='a'*64;self.assertEqual(dict(selected({'source':{'compared_articles':[{'raw_sha256':h,'slot':0}]}})),{})
 def test_selected_locus(self):
  h='a'*64;self.assertEqual(selected({'source':{'raw_sha256':h,'slot':2}})[h],{2})
 def test_ambiguous_gloss_not_linked(self):
  r=[{'edition':'en','raw_sha256':h,'senses':{0:['a gloss']}} for h in ('a'*64,'b'*64)]
  self.assertEqual(scope_matches({'gloss':'a gloss'},r),{})
 def test_witness_unknown_upper(self):
  p=dict(IPM={'s':[0,None]},F=[0,100]);cfg={'s':{'category':'subtitles'}};x,f=vector(cfg,p,True);self.assertAlmostEqual(f,100)
 def test_witness_clipped_F(self):
  p=dict(IPM={'s':[0,300]},F=[25,75]);cfg={'s':{'category':'subtitles'}}
  for high in (False,True):
   x,f=vector(cfg,p,high);self.assertAlmostEqual(f,p['F'][int(high)],8);self.assertGreaterEqual(x['s'],0);self.assertLessEqual(x['s'],300)
 def test_category_average(self):
  expected=(fscore({'s':{'category':'subtitles'}},{'s':5})+fscore({'n':{'category':'normative'}},{'n':4}))/2
  self.assertAlmostEqual(fscore(self.cfg,{'s':0,'t':10,'n':4}),expected)
if __name__=='__main__':unittest.main()
