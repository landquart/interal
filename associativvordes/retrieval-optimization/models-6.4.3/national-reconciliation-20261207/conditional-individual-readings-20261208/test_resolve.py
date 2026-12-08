import json,unittest
from resolve import equation, rank_safe, scope_ok
from queue_after import apply,key
class Tests(unittest.TestCase):
 def setUp(self):
  self.a={'source':['edition',1,0,'sha0','sense0'],'status':'undecided','holds':[]}
  self.b={'source':['edition',1,1,'sha1','sense1'],'status':'undecided','holds':[]}
  self.q={'slots':[self.a,self.b],'supplementary_slots':[],'all_prior_source_roles':[]}
  self.x={'slot':self.a,'prior_roles':[]}
 def test_explicit_and_unambiguous(self):
  self.assertEqual(equation('From un- + valuable. Piecewise doublet of invaluable.','un-','valuable'),'From un- + valuable. Piecewise doublet of invaluable.')
  self.assertIsNone(equation('From un- + valuable. Or borrowed independently.','un-','valuable'))
 def test_mirrors(self):
  row=[('existence',['external','preexistence\tnoun',8])]
  self.assertTrue(rank_safe(row,row,[],'existence'))
  self.assertFalse(rank_safe(row,row,[],'other'))
  self.assertFalse(rank_safe(row,[],[],'existence'))
  self.assertFalse(rank_safe(row,row,['retired'],'existence'))
 def test_protected(self):
  self.assertTrue(scope_ok(self.q,self.x,False))
  self.assertFalse(scope_ok(self.q|{'slots':[self.a,self.a]},self.x,False))
  self.assertFalse(scope_ok(self.q|{'slots':[self.a,self.b|{'holds':['lock']}]},self.x,False))
  self.assertFalse(scope_ok(self.q,self.x,True))
  self.assertFalse(scope_ok(self.q,self.x|{'prior_roles':[{}]},False))
  self.assertFalse(scope_ok(self.q|{'all_prior_source_roles':[{}]},self.x,False))
 def test_queue_keeps_other_reading(self):
  a=dict(language='en',family='f',reference='same\tnoun',source=self.a['source'],source_kind='primary',census_key='c',slot=self.a,prior_roles=[])
  b=a|dict(source=self.b['source'],slot=self.b)
  proof=a|dict(status='documented_formation_admission_separate',membership_admitted=False,frequency_changed=False)
  left,langs=apply([json.dumps(a),json.dumps(b)],{key(a):proof})
  self.assertEqual([json.loads(r) for r in left],[b])
  self.assertEqual(langs['en'],1)
if __name__=='__main__':unittest.main()
