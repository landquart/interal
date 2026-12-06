import unittest
from resolve_head_ipm import gate,exact_point,rank_update,recalc

class HeadGateTests(unittest.TestCase):
 def setUp(self):
  self.head={'exact_target':True,'lexical':2,'senses':2,'pos':'noun','etymology_number':1,'entry_is_form_or_alias':False,'form_or_alias_senses':0,'etymology_present':True,'raw_sha256':'test-locator'}
  self.by={'de':[dict(self.head)],'en':[dict(self.head)]};self.ms=[('scope',{'pos':'noun','locator':'test-locator'})]
 def check(self,by=None,wc=1,ms=None,forms=()):return gate('de','Probe',self.by if by is None else by,wc,self.ms if ms is None else ms,forms)
 def test_single_head(self):self.assertIsNone(self.check())
 def test_duplicate_identity(self):self.assertEqual(self.check(wc=2),'multiple_index_lexeme_ids')
 def test_native_missing(self):self.assertEqual(self.check(by={'en':[self.head]}),'native_exact_head_inventory_not_single')
 def test_pos_disagreement(self):self.assertEqual(self.check(by={'de':[self.head],'en':[dict(self.head,pos='verb')]}),'english_and_native_head_not_agreed')
 def test_competing_head(self):self.assertEqual(self.check(by=dict(self.by,fr=[dict(self.head,etymology_number=2)])),'competing_dictionary_head_or_form')
 def test_form_alias(self):self.assertEqual(self.check(by={'de':[dict(self.head,lexical=1)],'en':[self.head]}),'native_exact_head_inventory_not_single')
 def test_inflected(self):self.assertEqual(self.check(forms={'other'}),'attested_inflection_of_another_head')
 def test_no_locator(self):self.assertEqual(self.check(ms=[('scope',{'pos':'noun'})]),'no_existing_exact_dictionary_locator')
 def test_no_binding(self):self.assertEqual(self.check(ms=[]),'no_confirmed_binding')
 def test_member_pos(self):self.assertEqual(self.check(ms=[('scope',{'pos':'verb','locator':'test-locator'})]),'membership_pos_conflict')
 def test_point(self):
  o={'exact_rows':[['1','Probe',4.2]],'variant_rows':[],'observed_exact_spelling_IPM':4.2,'IPM':[0,4.2]}
  self.assertEqual(exact_point(o,[0,4.2]),[4.2,4.2]);self.assertIsNone(exact_point(o,[4.2,4.2]));self.assertIsNone(exact_point(dict(o,variant_rows=[['2','probe',1]]),[0,None]));self.assertIsNone(exact_point(dict(o,exact_rows=[]),[0,None]));
  with self.assertRaises(ValueError):exact_point(o,[0,3])
 def test_rank_strict(self):
  r={'documented_representative':None,'possible_documented_representatives':['a','b'],'documented_candidates':[{'lexeme':'a'},{'lexeme':'b'}]}
  r,_,_=rank_update(r,{'a':([10,20],True),'b':([5,10],False)});self.assertIsNone(r['documented_representative']);self.assertEqual(len(r['possible_documented_representatives']),2)
  r,_,_=rank_update(r,{'a':([11,20],True),'b':([5,10],False)});self.assertEqual(r['documented_representative'],'a')
 def test_rank_regression(self):
  r={'documented_representative':'a','possible_documented_representatives':['a'],'documented_candidates':[{'lexeme':'a'},{'lexeme':'b'}]}
  with self.assertRaises(ValueError):rank_update(r,{'a':([1,2],True),'b':([5,10],False)})
 def test_category_mean(self):
  f,c=recalc({'a':{'category':'web'},'b':{'category':'web'},'c':{'category':'subtitles'}},{'a':[0,0],'b':[300,300],'c':[300,300]});self.assertEqual(c['web']['mean_IPM'],[150,150]);self.assertEqual(c['web']['weight'],.5);self.assertAlmostEqual(f[0],f[1]);self.assertTrue(50<f[0]<100)
if __name__=='__main__':unittest.main()
