import json,sys,unittest
from pathlib import Path
from verify import archive,compile_full,c
db,p=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(p.read_text())
class Guards(unittest.TestCase):
 def setUp(self):self.db=c.ro(db)
 def tearDown(self):self.db.close()
 def test_full_real_proof(self):
  self.assertEqual(c.J(compile_full(self.db,y['native_source'])),c.J(y))
 def test_unverified_competing_scope_is_not_autobounded(self):
  self.assertEqual(len(y['skipped_direct']),1)
  self.assertIn(':fund:de:',y['skipped_direct'][0]['model'])
  self.assertNotIn(':fund:de:',' '.join(z['model'] for z in y['models']))
 def test_missing_and_tied_caps(self):
  d=archive(self.db,{'desinvestition':52,'attraktivieren':61.81695644748977})
  self.assertEqual(len(d['models']),4)
  self.assertEqual(len(d['skipped']),5)
 def test_invalid_nonfinite_cap(self):
  with self.assertRaises(ValueError):archive(self.db,{'attraktivieren':float('nan')})
if __name__=='__main__':unittest.main()
