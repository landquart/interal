import json
from pathlib import Path
import unittest
from scan_dissector_native_envelope import PREFIX, norm, upper

class NativeEnvelopeTest(unittest.TestCase):
    def test_includes_documented_and_extra_spelling_variants(self):
        for case in ("DISSECTOR", "dissectors’", "diſſector's", "dis-sec-tor", "dissecter", "disector", "díssector", "microdissection"):
            self.assertTrue(PREFIX.search(norm(case)), case)
    def test_excludes_different_similar_roots(self):
        for case in ("sector", "presector", "discreet", "disseiseor", "disestablish"):
            self.assertFalse(PREFIX.search(norm(case)), case)
    def test_bound_outward_and_uses_whole_neighbourhood(self):
        p=json.loads(Path(__file__).with_name("native-envelope.json").read_text())
        self.assertEqual(sum(p["wordforms"].values()),388)
        self.assertEqual(sum(x[2] for x in p["raw_row_loci"]),388)
        self.assertEqual(upper(388),"4.050269")
        self.assertFalse(p["source_point_or_sense_frequency_established"])
        self.assertTrue(p["not_using_omission_cutoff"])

if __name__=="__main__":
    unittest.main()
