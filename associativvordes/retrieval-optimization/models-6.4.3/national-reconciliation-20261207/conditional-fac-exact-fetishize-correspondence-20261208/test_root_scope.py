import copy,json,unittest
from pathlib import Path
from root_rank import covers_exact_readings
from root_scope import J
class Exact(unittest.TestCase):
 def test_all_three_required(self):
  data=json.loads(Path(__file__).with_name('root-decisions.json').read_text())
  slots=[{'source':p['source']} for p in data.values()]
  self.assertEqual(len(slots),3)
  self.assertTrue(covers_exact_readings(slots,slots))
  self.assertFalse(covers_exact_readings(slots[1:],slots))
  self.assertFalse(covers_exact_readings([slots[0]]*3,slots))
