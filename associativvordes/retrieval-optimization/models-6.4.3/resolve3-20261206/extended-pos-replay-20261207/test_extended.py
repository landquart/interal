import unittest
from extend_pos import exact_scope_pos
from raw_pos_update import SOURCES,strata
from audit_extended import fscore
class Tests(unittest.TestCase):
 def setUp(self):
  self.h='a'*64;self.pin='b'*64
  self.r={'edition':'fr','word':'mot','pos':'noun','raw_sha256':self.h,'source_sha256':self.pin,'line':2,'senses':[{'slot':0,'glosses':['mot'], 'alt':False}],'alias':False}
  self.p={'word':'mot','scope':'m','sense':'s','lexeme':'l','authority':'reviewed_exact_recipient_reuse_v1','gloss':'word','proof':{'exact_authorized_scope_locus':{'source_record_id':'1'},'archive_gloss':'word','lemma':'mot','raw_sha256':self.h,'source_edition_sha256':self.pin,'source_pos':'noun','original_line':2,'sense_slots':{'0':['mot']}}}
 def test_valid(self):self.assertEqual(exact_scope_pos(self.p,[self.r])['new_verified_locators'],{self.h:[0]})
 def test_bad_hash(self):self.r['raw_sha256']='c'*64;self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_bad_line(self):self.r['line']=3;self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_wrong_sense(self):self.p['proof']['sense_slots']={'1':['mot']};self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_wrong_pos(self):self.r['pos']='verb';self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_alias(self):self.r['senses'][0]['alt']=True;self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_archive_gloss_mismatch(self):self.p['proof']['archive_gloss']='other';self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_intake_valid(self):
  self.p={'word':'mot','scope':'m','sense':'s','lexeme':'l','authority':'stage642_admitted_experimental','source':{'intake_identity':{'id':'m','sense_id':'s','lexeme_id':'l','word':'mot','pos':'noun','source_loci':[['fr',self.pin,2,self.h,0]]}}};self.assertEqual(exact_scope_pos(self.p,[self.r])['new_verified_locators'],{self.h:[0]})
 def test_intake_identity_mismatch(self):
  self.p={'word':'mot','scope':'m','sense':'s','lexeme':'l','authority':'stage642_admitted_experimental','source':{'intake_identity':{'id':'m','sense_id':'wrong','lexeme_id':'l','word':'mot','pos':'noun','source_loci':[['fr',self.pin,2,self.h,0]]}}};self.assertIsNone(exact_scope_pos(self.p,[self.r]))
 def test_reconciled(self):
  c=SOURCES['fr/lexik.wikipedia.lemma.cleaned_ipm6.json'];self.assertEqual(float(strata(c,[[1,'NOUN','1.331','mot#NOUN']],1.331)['NOUN']),1.331);self.assertIsNone(strata(c,[[1,'NOUN','1.331','mot#NOUN']],2))
if __name__=='__main__':unittest.main()
