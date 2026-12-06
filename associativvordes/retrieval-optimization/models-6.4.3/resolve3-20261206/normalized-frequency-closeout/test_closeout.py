import unittest
from normalize_ipm_bounds import cap,key
from complete_heads import exact_point,normalized_gate
from resolve_head_ipm import rank_update
class CloseoutTests(unittest.TestCase):
 def test_case(self):self.assertEqual(cap('Haus',{'exact_rows':[],'variant_rows':[['1','haus',3.0]]}),3)
 def test_accent_not_assumed(self):self.assertIsNone(cap('café',{'exact_rows':[],'variant_rows':[['1','cafe',3.0]]}))
 def test_conservative_bucket(self):self.assertEqual(cap('café',{'exact_rows':[['1','café',3.0]],'variant_rows':[['2','cafe',4.0]]}),7)
 def test_no_match(self):self.assertIsNone(cap('Haus',{'exact_rows':[],'variant_rows':[]}))
 def test_duplicate(self):
  with self.assertRaises(ValueError):cap('Haus',{'exact_rows':[['1','Haus',3.0]],'variant_rows':[['1','haus',3.0]]})
 def test_head_point(self):self.assertEqual(exact_point({'exact_rows':[],'variant_rows':[['1','haus',3.0]]},[0,4],'Haus'),[3,3])
 def test_competing_variant(self):self.assertIsNone(exact_point({'exact_rows':[['1','café',3.0]],'variant_rows':[['2','cafe',4.0]]},[0,7],'café'))
 def test_conflict(self):
  with self.assertRaises(ValueError):exact_point({'exact_rows':[],'variant_rows':[['1','haus',3.0]]},[0,2],'Haus')
 def test_case_head_conflict(self):self.assertEqual(normalized_gate('de','Haus',{'en':[{'word':'haus'}]},1,[],set()),'competing_case_or_spelling_head')
 def test_tie_preserved(self):
  r={'documented_representative':None,'possible_documented_representatives':['a','b'],'documented_candidates':[{'lexeme':'a'},{'lexeme':'b'}]}
  r,_,_=rank_update(r,{'a':([1,1],True),'b':([1,1],True)});self.assertIsNone(r['documented_representative'])
if __name__=='__main__':unittest.main()
