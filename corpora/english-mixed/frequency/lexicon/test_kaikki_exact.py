#!/usr/bin/env python3
"""Unit probes for category separation; diagnostic fixtures, not Wiktionary evidence."""
from collections import Counter
import unittest
from build_kaikki_exact import generate
def fixture(word='read',pos='verb',sense=None,lang='en',**kw):
 return dict(word=word,pos=pos,lang_code=lang,senses=sense or [dict(glosses=['fixture'])],**kw)
def probe(x):
 return list(generate(x,1,Counter()))[0]
class Test(unittest.TestCase):
 def test_kind(self):
  direct,rel=probe(fixture())
  self.assertEqual(direct[:4],('read','VERB','verb','lexical'));self.assertEqual(rel,[])
  proper,_=probe(fixture(word='York',pos='name'))
  self.assertIn('proper',proper[3].split(','));self.assertNotIn('lexical',proper[3].split(','))
  short,_=probe(fixture(word='abbr',sense=[dict(glosses=['x'],tags=['abbreviation'])]))
  self.assertEqual(short[3],'short_sense')
  redirect,_=probe(fixture(redirects=['elsewhere']))
  self.assertEqual(redirect[3],'redirect')
 def test_forms_and_variants(self):
  form,rel=probe(fixture(word='wrote',sense=[dict(glosses=['fixture'],form_of=[dict(word='write')])]))
  self.assertEqual(form[3],'form')
  self.assertEqual(rel,[('wrote','VERB','form_of','write',1)])
  var,rel=probe(fixture(word='colour',sense=[dict(glosses=['fixture'],alt_of=[dict(word='color')],tags=['UK'])]))
  self.assertEqual(var[3:5],('alternate','UK'))
  self.assertEqual(rel[0][:4],('colour','VERB','alt_of','color'))
  bad,rel=probe(fixture(word='recieve',sense=[dict(glosses=['fixture'],alt_of=[dict(word='receive')],tags=['misspelling'])]))
  self.assertEqual(bad[3],'misspelling');self.assertEqual(rel,[])
 def test_proven_lexeme_may_cooccur_with_form(self):
  rec,rel=probe(fixture(word='bear',pos='noun',sense=[dict(glosses=['fixture'],form_of=[dict(word='bare')]),dict(glosses=['fixture'],tags=['UK'])]))
  self.assertEqual(rec[3:5],('form,lexical','UK'))
 def test_mapping_and_exclusions(self):
  self.assertEqual(probe(fixture(word='out',pos='particle'))[0][1],'PART')
  self.assertEqual(probe(fixture(word='that',pos='conj'))[0][1],'')
  self.assertEqual(list(generate(fixture(word='not a word'),1,Counter())),[])
  self.assertEqual(list(generate(fixture(lang='it'),1,Counter())),[])
if __name__=='__main__':unittest.main()
