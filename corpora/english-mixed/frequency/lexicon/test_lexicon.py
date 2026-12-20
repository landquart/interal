import sqlite3, unittest
from pathlib import Path
from build_lexicon import query
from collections import Counter
ROOT=Path(__file__).parent
DB=ROOT/'output/english-evidence.sqlite'
def inf(word):
 return {(r['lemma'],r['upos'],r['source']) for r in query(DB,surface=word)['inflections']}
class Checks(unittest.TestCase):
 def test_saw_ambiguity(self):
  self.assertLessEqual({('see','VERB','ewt218'),('saw','NOUN','ewt218')},inf('saw'))
 def test_went(self):
  self.assertIn(('go','VERB','unimorph'),inf('went'))
 def test_children(self):
  self.assertIn(('child','NOUN','ewt218'),inf('children'))
 def test_be(self):
  self.assertIn(('be','AUX','ewt218'),inf('are'))
 def test_that_tags(self):
  self.assertLessEqual({'SCONJ','DET','PRON'},{p for l,p,s in inf('that') if l=='that' and s=='ewt218'})
 def test_to_tags(self):
  self.assertLessEqual({'PART','ADP'},{p for l,p,s in inf('to') if l=='to' and s=='ewt218'})
 def test_exclude_typo(self):
  self.assertFalse(any(l in {'too','the','do'} and s=='ewt218' for l,p,s in inf('to')))
  self.assertFalse(any(l in {'then','than'} and s=='ewt218' for l,p,s in inf('that')))
 def test_case(self):
  self.assertTrue(any(r['source']=='oewn2025' and r['layer']=='cased' for r in query(DB,lemma='American',upos='ADJ')['headwords']))
  self.assertFalse(any(r['source']=='oewn2025' for r in query(DB,lemma='american',upos='ADJ')['headwords']))
 def test_nfc(self):
  cooked='café';decomp='cafe\u0301'
  a=query(DB,lemma=cooked,upos='NOUN')
  self.assertTrue(a['headwords'])
  self.assertEqual(a,query(DB,lemma=decomp,upos='NOUN'))
 def test_unknown(self):
  self.assertFalse(query(DB,lemma="zz_nonword_stage_validation")['headwords'])
 def test_filters(self):
  cand=query(DB,surface='children',lemma='child',upos='NOUN')['inflections']
  self.assertTrue(cand)
  self.assertTrue(all(r['upos']=='NOUN' and r['lemma']=='child' for r in cand))
 def test_nonlexical(self):
  with sqlite3.connect(DB) as db:
   nn=db.execute("SELECT COUNT(*) FROM inflections WHERE upos in ('PROPN','SYM','NUM','X','PUNCT') AND layer='lexical'").fetchone()[0]
   self.assertEqual(nn,0)
 def test_rare_paradigm_stays_candidate(self):
  rows=query(DB,surface='rastrographies',lemma='rastrography',upos='NOUN')['inflections']
  self.assertTrue(rows)
  self.assertTrue(all(r['evidence_class']=='paradigm_only' for r in rows))
 def test_valid_noun_verb_collision(self):
  rows=inf('eats')
  self.assertLessEqual({('eat','NOUN','ewt218'),('eat','VERB','ewt218')},rows)
if __name__=='__main__':unittest.main()
