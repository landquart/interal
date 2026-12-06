import unittest
from surface_floors import pure_form,unambiguous,key,forms
from apply import apply_cap
from full_scan import meet

def record(word,pos,senses,sha,ed='en',fs=()):
 return dict(d=dict(word=word,pos=pos,senses=senses),sha=sha,edition=ed,forms=set(fs),source_sha256='p',line=1)
class Bounds(unittest.TestCase):
 def test_no_cap_for_unknown_without_proof(self):self.assertEqual(meet([0,None],[0,None]),[0,None])
 def test_cap(self):self.assertEqual(apply_cap([2,None],5),[2,5])
 def test_floor(self):self.assertEqual(meet([0,5],[2,None]),[2,5])
 def test_conflict(self):
  with self.assertRaises(ValueError):meet([0,1],[2,None])
 def test_form_only(self):self.assertTrue(pure_form({'pos':'verb','senses':[{'form_of':[{'word':'act'}]}]},'act','verb'))
 def test_competing_form(self):self.assertFalse(pure_form({'pos':'verb','senses':[{'form_of':[{'word':'act'},{'word':'play'}]}]},'act','verb'))
 def test_unambiguous_reverse(self):
  r=record('act','verb',[{'glosses':['do']}],'a',fs=['acted']);h={('en','acted'):{'en':{'a':r}}};self.assertIsNotNone(unambiguous('en','act','acted','verb',{'en':r},h))
 def test_other_reading_blocks(self):
  r=record('act','verb',[{'glosses':['do']}],'a',fs=['acted']);q=record('acted','adj',[{'glosses':['performed']}],'b');h={('en','acted'):{'en':{'a':r,'b':q}}};self.assertIsNone(unambiguous('en','act','acted','verb',{'en':r},h))
 def test_no_dictionary_reading(self):
  r=record('act','verb',[{'glosses':['do']}],'a',fs=['acted']);self.assertIsNone(unambiguous('en','act','acted','verb',{'en':r},{}))
 def test_case_mismatch(self):
  r=record('act','verb',[{'glosses':['do']}],'a',fs=['acted']);h={('en','acted'):{'en':{'a':r}}};self.assertIsNone(unambiguous('en','act','ACTED','verb',{'en':r},h))
 def test_punctuation_rejected(self):
  r=record('act','verb',[{'glosses':['do']}],'a',fs=['acted']);self.assertIsNone(unambiguous('en','act','acted!','verb',{'en':r},{}))
if __name__=='__main__':unittest.main()
