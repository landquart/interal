import copy,json,unittest
from pathlib import Path
from apply import exact
class UncertaintyTests(unittest.TestCase):
 def setUp(self):self.d=json.loads(Path('input.json').read_text())
 def test_both_routes_and_public_witnesses_are_preserved(self):
  self.assertTrue(exact(self.d));t=copy.deepcopy(self.d);t['evidence']['unresolved_competing_routes'].pop('direct_prefixation_to_existing_noun');self.assertFalse(exact(t))
 def test_a_wrong_lexical_reading_does_not_close(self):
  self.d['slot_gloss']=['Unable to enter.'];self.assertFalse(exact(self.d))
