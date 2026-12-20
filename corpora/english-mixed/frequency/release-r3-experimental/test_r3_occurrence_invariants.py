#!/usr/bin/env python3
"""Synthetic unit fixtures only; not linguistic corpus inputs or acceptance items."""
import unittest
from replay_r3_candidate import edits,oldr2,base

def T(f,l,u,x,a,b,m='_',space=False):
 return [f,l,u,x,m,space,a,b]
def target(id,source,mode,start,end,chosen,exact=None):
 return {'id':id,'mode':mode,'clean_sha':base.HASH(source.encode()),'surface':source[start:end],'exact_span':[start,end],'chosen':chosen,'exact_token':exact}
class Exact(unittest.TestCase):
 def test_offsets_and_source_invariant_for_label_edit(self):
  raw='walked far';curr=T('walked','walk','VERB','VBN',0,6,space=True);seq=[(1,1,curr),(1,2,T('far','far','ADV','RB',7,10))]
  q=target('ExampleA',raw,'real_error',0,6,['walked','ADJ','JJ','Degree=Pos'],[1,1,curr])
  r,p=edits(raw,seq,[q]);self.assertEqual(r[0][2],['walked','walked','ADJ','JJ','Degree=Pos',True,0,6]);self.assertEqual(r[1],seq[1]);self.assertEqual(p['ExampleA']['expected_old_records'],[seq[0]])
 def test_reject_stale_before_labels(self):
  raw='ab';cur=T('ab','a','NOUN','NN',0,2);q=target('E001',raw,'real_error',0,2,['other','ADJ','JJ','_'],[1,1,T('ab','wrong','NOUN','NN',0,2)])
  with self.assertRaises(AssertionError):edits(raw,[(1,1,cur)],[q])
 def test_exact_merge_drops_two_inclusive_tokens_one_real_word(self):
  raw='ux-yz';cir=[(1,1,T('ux','ux','NOUN','NN',0,2)),(1,2,T('-','-','PUNCT','HYPH',2,3)),(1,3,T('yz','yz','ADJ','JJ',3,5,space=True))]
  q=target('E026',raw,'boundary_error',0,5,['ux-yz','ADJ','JJ','Degree=Pos'])
  r,p=edits(raw,cir,[q]);self.assertEqual(r,[(1,1,T(raw,raw,'ADJ','JJ',0,5,'Degree=Pos',True))]);self.assertEqual(p['E026']['expected_old_records'],cir)
 def test_technical_name_crosses_mistaken_sentence_boundary(self):
  raw='XYZ.io tool';old=[(1,4,T('XYZ','xyz','NOUN','NNS',0,3)),(1,5,T('.','.','PUNCT','.',3,4)),(2,1,T('io','io','INTJ','UH',4,6,space=True)),(2,2,T('tool','tool','NOUN','NN',7,11))]
  q=target('E031',raw,'boundary_error',0,6,['xyz.io','PROPN','NNP','Number=Sing'])
  after,p=edits(raw,old,[q]);self.assertEqual(after[1],old[3]);self.assertEqual(after[0][2][0],'XYZ.io');self.assertEqual(after[0][2][6:8],[0,6])
 def test_does_not_merge_across_internal_whitespace(self):
  raw='ux -yz';cir=[(1,1,T('ux','ux','NOUN','NN',0,2,space=True)),(1,2,T('-','-','PUNCT','HYPH',3,4)),(1,3,T('yz','yz','ADJ','JJ',4,6))]
  q=target('E026',raw,'boundary_error',0,6,['ux-yz','ADJ','JJ','Degree=Pos'])
  with self.assertRaises(AssertionError):edits(raw,cir,[q])
 def test_match_exact_previous_r2_address(self):
  t0=T('ux','ux','NOUN','NN',0,2);t1=T('ux','ux','ADJ','NN',0,2)
  i={'ordinal_sentence':3,'ordinal_token':2,'expected_old_token':t0,'revised_token':t1}
  self.assertEqual(oldr2([(3,2,t0)],[i]),[(3,2,t1)])
  with self.assertRaises(AssertionError):oldr2([(3,1,t0)],[i])

if __name__=='__main__':unittest.main()
