import copy,json,sys,unittest
from pathlib import Path
from verify_cross import compile_full,ro
from archive_compile import compile_db
from apply_bounds import J
p,u=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(u.read_text())
class Checks(unittest.TestCase):
 def setUp(self):self.c=ro(p)
 def tearDown(self):self.c.close()
 def test_full_real_proof(self):
  self.assertEqual(J(compile_full(self.c,y['native'])),J(y))
 def test_omitting_proved_native_caps_leaves_only_reused_son(self):
  q=compile_db(self.c,{})
  self.assertEqual({v['model'] for v in q['models']},{'stage643:model:son:de:latin-pivot:resonans'})
 def test_no_hyphen_zero_assumption(self):
  self.assertIn('stage643:model:dic:en:latin-pivot:contradictio',y['skipped'])
  d=copy.deepcopy(y['native'])
  del d['en'][1]['unfiltered_additional']['assigner']
  with self.assertRaisesRegex(ValueError,'prefilter|roster'):compile_full(self.c,d)
if __name__=='__main__':unittest.main()
