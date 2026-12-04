from pathlib import Path
import copy,json,math,unittest
from load_stage643_reviewed_frequency_batches import verified_dlex_literal
p=Path(__file__).with_name("stage643-dlex-unique-adjectives-wave09.json")
cases=json.loads(p.read_bytes())
source={}
for n in cases["model_packet_pins"]:
    for r in json.loads(p.with_name(n).read_bytes())["records"]:
        source[r["scope"]]=r

class DlexUniqueAdjective(unittest.TestCase):
    def test_exact_floors_recalculate(self):
        for r in cases["rows"]:
            a=verified_dlex_literal(r,source[r["scope"]],"adj")
            self.assertTrue(all(math.isclose(x,y,abs_tol=1e-9) for x,y in zip(a,r["F"])))
    def test_case_or_publisher_drift_cannot_rebind(self):
        for r in cases["rows"]:
            for changes in ({"lexical_editorial":"wrong"},{"excluded_uppercase_noun_locus":[1,"Unexpected",2,"0.01635"]}):
                with self.assertRaisesRegex(ValueError,"unique head provenance drift"):
                    verified_dlex_literal({**r,**changes},source[r["scope"]],"adj")
    def test_reading_bridge_cannot_replace_exact_head(self):
        for r in cases["rows"]:
            m=copy.deepcopy(source[r["scope"]]);m["source"]["identity_bridge"]="same-looking word"
            with self.assertRaisesRegex(ValueError,"unique head provenance drift"):
                verified_dlex_literal(r,m,"adj")
