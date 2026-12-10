"""One historical reading, noncanonical only, preserved original glossary."""
from pathlib import Path
import copy,json,sys,unittest
from apply import patch,ro
db,ev,w=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(ev.read_text())
class Checks(unittest.TestCase):
 def setUp(self):self.c=ro(db)
 def tearDown(self):self.c.close()
 def test_keeps_archive_gloss_and_does_not_bind(self):
  r=patch(self.c,y,w)
  self.assertEqual(len(r),1)
  self.assertEqual(r[0]['glosses'],y[0]['glosses'])
  self.assertIsNone(r[0]['canonical_binding'])
  self.assertIsNone(r[0]['frequency_point_or_transfer'])
  self.assertTrue(r[0]['scope_remains_open'])
 def test_wrong_slot_rejected(self):
  z=copy.deepcopy(y);z[0]['source'][1]=519864
  with self.assertRaisesRegex(ValueError,'exact residual roster'):patch(self.c,z,w)
 def test_automatic_admission_rejected(self):
  z=copy.deepcopy(y);z[0]['model_candidate']='stage643:model:st:en:latin-pivot:status'
  with self.assertRaisesRegex(ValueError,'unapproved extended ST claim'):patch(self.c,z,w)
if __name__=='__main__':unittest.main()
