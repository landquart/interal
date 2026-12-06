import unittest
from decimal import Decimal as D
from raw_pos_update import scope_pos,unique_head,strata,SOURCES
from recorded_pool import cap,strictly_above,classify
class Tests(unittest.TestCase):
 def article(self,edition='fr',pos='noun',raw='a',slot=0,alt=False,word='test'):
  return dict(edition=edition,pos=pos,raw_sha256=raw,word=word,alias=False,senses=[dict(slot=slot,glosses=['exact'],alt=alt)],etymology_present=True)
 def test_literal_slot(self):self.assertEqual(scope_pos(dict(word='test',gloss='exact'),[self.article()])['pos'],'noun')
 def test_wrong_slot(self):
  p=dict(word='test',gloss='different',source=dict(reading_alignment=dict(source_slots=[dict(raw_sha256='a',slots=[1])])))
  self.assertIsNone(scope_pos(p,[self.article()]))
 def test_reviewed_slot(self):
  p=dict(word='test',gloss='different',source=dict(target_evidence=[dict(article=dict(raw_sha256='a'),slots=[0])]))
  self.assertEqual(scope_pos(p,[self.article()])['pos'],'noun')
 def test_homonyms(self):self.assertIsNone(scope_pos(dict(word='test',gloss='exact'),[self.article(),self.article(pos='adj',raw='b')]))
 def test_duplicate_head(self):
  rs=[self.article(),self.article(edition='en',raw='b'),self.article(raw='c')];self.assertIsNone(unique_head(rs,'test','fr','noun',{'a'}))
 def test_unique_head(self):self.assertIsNotNone(unique_head([self.article(),self.article(edition='en',raw='b')],'test','fr','noun',{'a'}))
 def test_strata(self):
  c=SOURCES['fr/lexik.wikipedia.lemma.cleaned_ipm6.json'];self.assertEqual(strata(c,[[1,'NOUN','2'],[2,'VERB','3']],5),{'NOUN':D(2),'VERB':D(3)});self.assertIsNone(strata(c,[[1,'NOUN','2']],5))
 def test_merged_russian(self):
  c=SOURCES['ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json'];self.assertEqual(c['tags']['adj'],c['tags']['adv'])
 def test_unknown_not_zero(self):self.assertIsNone(cap('a',dict(exact_rows=[],variant_rows=[],IPM=[0,None])))
 def test_case_ceiling(self):self.assertEqual(cap('Test',dict(exact_rows=[],variant_rows=[['1','test',2],['2','téšt',3]],IPM=[0,None])),5)
 def test_tie(self):self.assertFalse(strictly_above(2,[2]));self.assertTrue(strictly_above(2,[1]))
 def test_recorded_competitor(self):
  r=dict(model='m',family='f',language='fr',documented_representative='x',possible_documented_representatives=['x'],strict_representative_within_documented_and_recorded_residual_pool='x',documented_candidates=[dict(lexeme='x',F=[20,30])],open_external_competitors=[['w\tnoun',40]],open_internal_competitors=[],open_prior_competitors=[],new_or_changed_model_competitor_coverage_requires_recheck=False)
  self.assertIsNone(classify(r,{('fr','w'):{'F_upper':20}}, {})['strict_recorded_representative']);self.assertEqual(classify(r,{('fr','w'):{'F_upper':19}}, {})['strict_recorded_representative'],'x')
 def test_recheck_blocks(self):
  r=dict(model='m',family='f',language='fr',documented_representative='x',possible_documented_representatives=['x'],strict_representative_within_documented_and_recorded_residual_pool=None,documented_candidates=[dict(lexeme='x',F=[20,30])],open_external_competitors=[],open_internal_competitors=[],open_prior_competitors=[],new_or_changed_model_competitor_coverage_requires_recheck=True)
  self.assertIsNone(classify(r,{}, {})['strict_recorded_representative'])
if __name__=='__main__':unittest.main()
