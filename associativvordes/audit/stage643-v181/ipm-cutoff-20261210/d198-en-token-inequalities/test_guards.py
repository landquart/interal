import json,sys,unittest
from pathlib import Path
from check import cfg,compile,ro
db,p=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(p.read_text())
class Guards(unittest.TestCase):
 def setUp(self):self.db=ro(db)
 def tearDown(self):self.db.close()
 def test_full_real_proof(self):
  self.assertEqual(compile(self.db,y['native']),y)
 def test_phrase_not_calculated_from_absence(self):
  k='active material';a,b=k.split()
  for s,x in y['word_and_phrase_caps'][k]['upper_IPM'].items():
   cc=y['component_caps']
   self.assertEqual(x,cc[k]['upper_IPM'][s]+min(cc[a]['upper_IPM'][s],cc[b]['upper_IPM'][s]))
  self.assertGreater(y['word_and_phrase_caps'][k]['F'][1],33.333)
 def test_unsolved_still_unsolved(self):
  self.assertIn('stage643:model:ag:en:latin-pivot:agens',y['waiting'])
  self.assertEqual(len(y['models']),12)
 def test_ownership_or_negation_not_overstated(self):
  self.assertFalse(y['global_certified'])
  self.assertEqual(y['member_or_frequency_writes'],0)
if __name__=='__main__':unittest.main()
