import unittest
from unittest.mock import patch
from head_replay import gate
from expanded import lif_strata,qround,D,DEN
from archive_pos import scope_pos
class TestHeadGate(unittest.TestCase):
 def setUp(self):
  self.r=dict(edition='en',word='test',pos='noun',raw_sha256='a'*64,alias=False,etymology_number=None,etymology_present=True,senses=[dict(alt=False,glosses=['trial'])]);self.ms=[('m',{})]
 def test_valid(self):
  with patch('head_replay.scope_pos',return_value={'pos':'noun','matched_records':['a'*64]}):self.assertIsNone(gate('en','test',[self.r],None,{'i'},self.ms,{})[1])
 def test_competing_id(self):self.assertEqual(gate('en','test',[self.r],None,{'i','j'},self.ms,{})[1],'multiple_lexeme_IDs')
 def test_reverse(self):self.assertEqual(gate('en','test',[self.r],{1},{'i'},self.ms,{})[1],'reverse_inflection')
 def test_no_membership(self):self.assertEqual(gate('en','test',[self.r],None,{'i'},[],{})[1],'no_membership')
 def test_two_heads(self):self.assertEqual(gate('en','test',[self.r,self.r],None,{'i'},self.ms,{})[1],'nonunique_dictionary_head')
 def test_alias(self):self.assertEqual(gate('en','test',[dict(self.r,alias=True)],None,{'i'},self.ms,{})[1],'competing_form_or_head')
 def test_unlinked(self):
  with patch('head_replay.scope_pos',return_value={'pos':'noun','matched_records':[]}):self.assertEqual(gate('en','test',[self.r],None,{'i'},self.ms,{})[1],'scope_not_linked')
 def test_missing_etymology(self):self.assertEqual(gate('en','test',[dict(self.r,etymology_present=False)],None,{'i'},self.ms,{})[1],'pos_or_etymology_conflict')
class TestLif(unittest.TestCase):
 def test_exact(self):
  rows=[[1,'test','N',100,'x'],[2,'test','V',50,'x']];r=lif_strata('test',rows,qround(D(150)*1000000/DEN));self.assertEqual(r['N'],D(100)*1000000/DEN)
 def test_wrong_aggregate(self):self.assertIsNone(lif_strata('test',[[1,'test','N',100,'x']],50))
 def test_wrong_spelling(self):self.assertIsNone(lif_strata('test',[[1,'TEST','N',100,'x']],qround(D(100)*1000000/DEN)))
class TestArchive(unittest.TestCase):
 def test_conflicting_pos(self):
  p=dict(scope='m',word='mot',language='fr',family='et11:family:x',gloss='word',lexeme='et11:lexeme:1',sense='et11:sense:1');v=dict(raw=dict(pos='noun',current_status='confirmed',correction_status='retained',word='mot',language='fr',family='x',sense='word',id='1'),locator={},id='r');
  with patch('archive_pos.exact_scope_pos',return_value={'pos':'verb'}):self.assertIsNone(scope_pos(p,[],{'m':(v,'hash')}))
 def test_wrong_family(self):
  p=dict(scope='m',word='mot',language='fr',family='et11:family:x',gloss='word',lexeme='et11:lexeme:1',sense='et11:sense:1');v=dict(raw=dict(pos='noun',current_status='confirmed',correction_status='retained',word='mot',language='fr',family='y',sense='word',id='1'),locator={},id='r');
  with patch('archive_pos.exact_scope_pos',return_value=None):self.assertIsNone(scope_pos(p,[],{'m':(v,'hash')}))
if __name__=='__main__':unittest.main()
