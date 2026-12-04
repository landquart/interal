"""Refuse cross-case, cross-source and false token-POS reuse."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from load_stage643_reviewed_frequency_batches import verified_dlex_literal

ROOT=Path(__file__).parent
ROW,=json.loads((ROOT/"stage643-lumineszenz-dlex-floor.json").read_text())["rows"]
MODEL,=[r for r in json.loads((ROOT/"stage643-german-reviewed-models-01.json").read_text())["records"] if r["scope"]==ROW["scope"]]

class DlexLiteralTest(unittest.TestCase):
    def test_exact_floor_reproduces(self):
        self.assertEqual(verified_dlex_literal(ROW,MODEL,"noun"),ROW["F"])

    def test_no_lowercase_transfer(self):
        r=deepcopy(ROW);r["original_case_lexical_locus"][1]="lumineszenz"
        with self.assertRaises(ValueError):verified_dlex_literal(r,MODEL,"noun")

    def test_no_token_POS_claim(self):
        r=deepcopy(ROW);r["original_token_POS_claimed"]=True
        with self.assertRaises(ValueError):verified_dlex_literal(r,MODEL,"noun")

    def test_exact_lowercase_and_distinct_noun(self):
        r,=json.loads((ROOT/"stage643-solitaer-exact-case-dlex-floor.json").read_text())["rows"]
        m,=[a for a in json.loads((ROOT/"stage643-german-reviewed-models-01.json").read_text())["records"] if a["scope"]==r["scope"]]
        self.assertEqual(verified_dlex_literal(r,m,"adj"),r["F"])
        r["excluded_uppercase_noun_locus"][1]="solitär"
        with self.assertRaises(ValueError):verified_dlex_literal(r,m,"adj")

if __name__=="__main__":unittest.main()
