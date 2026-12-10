import json,unittest
from apply import H,check_previous
class BoundedUpgradeTest(unittest.TestCase):
 def setUp(self):
  self.source=['source-fingerprint',2,0,'raw-fingerprint','sense-id']
  self.old={'disposition':'bounded_formation_subreading_only','proposed_model':'old-model','source':self.source,'raw_glosses':['same reading']}
  self.new={'proof':{},'proposed_model':'old-model','source':self.source,'raw_glosses':['same reading']}
 def validate(self, old, recorded_model=None):
  s=json.dumps(old,sort_keys=True)
  self.new['proof']['prior_bounded_overlay_SHA']=H(s)
  check_previous([(s,recorded_model)],self.new)
 def test_accepts_exact_verified_bounded_replay(self):
  self.validate(self.old)
 def test_accepts_exact_prior_rejoined_bounded_replay(self):
  self.validate(dict(self.old,disposition='prior_evidence_rejoined_bounded_formation_subreading_only'))
 def test_rejects_replacing_confirmed_model(self):
  with self.assertRaises((ValueError,RuntimeError,AssertionError,SystemExit)):
   self.validate(self.old,'already-confirmed')
 def test_rejects_unscoped_or_wrong_formation(self):
  for key,bad in [('proposed_model','unrelated'),('disposition','protected'),('source',[]),('raw_glosses',['different reading'])]:
   with self.subTest(key=key):
    with self.assertRaises((ValueError,RuntimeError,AssertionError,SystemExit)):
     self.validate(dict(self.old,**{key:bad}))
 def test_ordinary_fresh_slot_only(self):
  check_previous([(None,None)],self.new)
  with self.assertRaises((ValueError,RuntimeError,AssertionError,SystemExit)):
   check_previous([(json.dumps(self.old),None)],self.new)
if __name__=='__main__':unittest.main()
