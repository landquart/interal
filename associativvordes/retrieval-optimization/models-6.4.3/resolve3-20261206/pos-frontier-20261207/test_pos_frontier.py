import unittest
from pos_frontier import book_cap,pos_cap,tighten,BOOK
from raw_pos_update import SOURCES
class TestBounds(unittest.TestCase):
 def test_no_absent_zero(self):self.assertIsNone(book_cap('a',[]))
 def test_wrong_spelling(self):self.assertIsNone(book_cap('a',[[1,'à','NOM','0','0','à','1']]))
 def test_positive_form(self):self.assertIsNone(book_cap('a',[[1,'a','NOM','0','0.01','a','1']]))
 def test_explicit_zeros(self):self.assertEqual(book_cap('a',[[1,'a','NOM','0','0','a','1'],[2,'à','VER','0','0','à','1']]),.02)
 def observation(self,v):return dict(exact_rows=[['1','a',v]],variant_rows=[],observed_exact_spelling_IPM=v,source_sha256='fixture')
 def test_pos_unknown_included(self):
  x=pos_cap(BOOK,'a','noun',self.observation(10),[0,10],[[1,'NOM','2'],[2,'VER','6'],[3,'','2']]);self.assertEqual(x['new_IPM'],[0,4])
 def test_adj_subtypes(self):
  x=pos_cap(BOOK,'a','adj',self.observation(10),[0,10],[[1,'ADJ','2'],[2,'VER','6'],[3,'ADJ:ind','2']]);self.assertEqual(x['new_IPM'],[0,4])
 def test_reconciliation(self):self.assertIsNone(pos_cap(BOOK,'a','noun',self.observation(9),[0,9],[[1,'NOM','2'],[2,'VER','6']]))
 def test_no_pos_zero(self):self.assertIsNone(pos_cap(BOOK,'a','noun',self.observation(9),[0,9],[[1,'VER','9']]))
 def test_ambiguous_prior_retained(self):
  r=dict(language='fr',model='m',open_external_competitors=[],open_prior_competitors=[['outside_open','x',80]])
  models={'m':[('m','f','fr',{'outside_open':[{'scope':'x','word':'a','upper_F':85},{'scope':'x','word':'b','upper_F':90}]})]}
  self.assertEqual(tighten(r,{}, {('fr','a'):{'F_upper':1}},models,{})[1],[['outside_open','x',80]])
if __name__=='__main__':unittest.main()
