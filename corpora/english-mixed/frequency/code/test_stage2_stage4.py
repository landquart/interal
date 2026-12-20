import unittest,re,hashlib
import clean_stage2 as s
import annotate_stage4 as a
class Structural(unittest.TestCase):
 def clean(self,text,genre='conversation',source='CORAAL/DCB-2018.10.06'):
  v,p,e=s.clean(dict(text=text,genre=genre,source=source)); self.assertIsNone(e); self.assertEqual(len(v),len(text));self.assertEqual(v.count('\n'),text.count('\n'));return v,p
 def test_utterances(self):
  for q in ["[Mm-hm.] I know [what you mean.]","My Lords, I beg to move","C++ eBay Use HTTPS col. Smith","History","I mean you see why"]:
   self.assertEqual(self.clean(q)[0],q)
 def test_technical(self):
  v,p=self.clean('The article&nbsp;was clear. Write to a@example.test.\nUse <em>real words</em>. Desktop link https://example.test/xy.\nNext&NewLine;Keep offset','forum','SE')
  self.assertNotIn('nbsp',v);self.assertNotIn('example',v);self.assertIn('Article'.lower(),v);self.assertIn('real words',v);self.assertEqual(len(p),5+1)
 def test_copyright_credits(self):
  q='The newspaper published a photo by Ana.\nPhoto by Ana. CC BY 4.0\nA capital name.'
  v,p=self.clean(q,'news','Global Voices');self.assertIn('published a photo by Ana',v);self.assertNotIn('CC BY 4.0',v)
 def test_book(self):
  v,p=self.clean("[Illustration: Example Person]\nChapter X.\nHistory of _many_ things.\n",'fiction','Project Gutenberg')
  self.assertNotIn('Example Person',v);self.assertIn('History',v);self.assertIn('many',v);self.assertIn('Chapter',v)
 def test_split(self):
  t='Curious news. ' * 6000+'Won’t be lost.'
  p=list(a.safe_cuts(t,2000));self.assertEqual(''.join(z for _,z in p),t)
  self.assertTrue(all(t[i:i+len(z)]==z for i,z in p))
 def test_subwords(self):
  self.assertEqual(a.subspans("Don't",0,5,['Do',"n't"]),([(0,2),(2,5)],False))
  self.assertEqual(a.subspans('cannot',0,6,['can','not']),([(0,3),(3,6)],False))
  self.assertEqual(a.subspans('gonna',0,5,['going','to']),([(0,5),(0,5)],True))
if __name__=='__main__':unittest.main()
