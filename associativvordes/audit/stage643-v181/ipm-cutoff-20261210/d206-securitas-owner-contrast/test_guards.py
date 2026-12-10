"""One strict child only, with unchanged difficult parent references."""
from pathlib import Path
import json,sys,tempfile,unittest
from verify_current import compile,ro,M,FROZEN
p,f,w=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(w.read_text())
class Checks(unittest.TestCase):
 def setUp(self):self.c=ro(p)
 def tearDown(self):self.c.close()
 def test_full_real_proof(self):
  self.assertEqual(compile(self.c,f),y)
 def test_legacy_references_are_preserved(self):
  self.assertEqual(len(y['models']),2)
  for z in y['models']:
   self.assertEqual(z['model'],M)
   refs={e[1] for e in z['parent_exact_roster']}
   self.assertTrue({'sure','sure-handed'}<=refs)
   self.assertEqual(len(z['archive_all']),30)
   self.assertLess(z['maximum_possible_F'],z['F'][0])
 def test_source_change_never_reuses_certificate(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'frozen.json';r.write_text(f.read_text()+' ')
   with self.assertRaisesRegex(ValueError,'checksum'):compile(self.c,r)
if __name__=='__main__':unittest.main()
