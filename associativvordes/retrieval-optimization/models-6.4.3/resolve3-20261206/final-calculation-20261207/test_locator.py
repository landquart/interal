import unittest
from locator_replay import reciprocal, locator, valid_head, head_gate

def head(word, forms=(), pos='noun', edition='de', digest='a'*64):
 return dict(word=word,pos=pos,edition=edition,raw_sha256=digest,source_sha256='b'*64,line=19,senses=[dict(slot=0,glosses=['example'],alt=False)],etymology_number=1,etymology_present=True,alias=False,forms=[dict(form=w,tags=t) for w,t in forms])
class LocatorTests(unittest.TestCase):
 def setUp(self):
  self.a=head('Agent',[('Agentin',['feminine'])]);self.b=head('Agentin',[('Agent',['masculine'])]);self.p=dict(word='Agent',authority='reviewed_exact_recipient_reuse_v1',scope='et11:membership:1',lexeme='et11:lexeme:1',sense='et11:sense:1',proof=dict(exact_authorized_scope_locus={'source_record_id':1},raw_sha256='a'*64,source_edition_sha256='b'*64,original_line=19,source_pos='noun',slot=0,reason='accepted prior proof'))
 def test_reciprocal(self): self.assertTrue(reciprocal('Agent',self.a,self.b))
 def test_not_reciprocal(self): self.b['forms']=[];self.assertFalse(reciprocal('Agent',self.a,self.b))
 def test_inflected(self): self.b['forms'][0]['tags'].append('plural');self.assertFalse(reciprocal('Agent',self.a,self.b))
 def test_adjective(self): self.b['pos']='adj';self.assertFalse(reciprocal('Agent',self.a,self.b))
 def test_positive_locator(self): self.assertIsNotNone(locator(self.p,self.a))
 def test_wrong_hash(self): self.a['raw_sha256']='c'*64;self.assertIsNone(locator(self.p,self.a))
 def test_wrong_line(self): self.a['line']=20;self.assertIsNone(locator(self.p,self.a))
 def test_wrong_scope(self): self.p['scope']='et11:membership:2';self.assertIsNone(locator(self.p,self.a))
 def test_wrong_slot(self): self.p['proof']['slot']=5;self.assertIsNone(locator(self.p,self.a))
 def test_alias(self): self.a['alias']=True;self.assertFalse(valid_head(self.a,'Agent'))
 def test_competing_head(self):
  h=head('Agent',pos='verb',edition='en');self.assertEqual(head_gate('de','Agent',[self.a,h],[],[self.a,h],[])[1],'competing_form_or_head')
if __name__=='__main__':unittest.main()
