"""Regression controls about two typed Russian corpus sources."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from load_stage643_reviewed_frequency_batches import verified_russian_dual_pos

ROOT=Path(__file__).parent
ROWS=json.loads((ROOT/"stage643-fresh-russian-noun-pos-floors.json").read_text())["rows"]
MODELS={r["scope"]:r for n in ("stage643-short-russian-reviewed-models-01.json","stage643-russian-companions-reviewed-models-02.json")
        for r in json.loads((ROOT/n).read_text())["records"]}

class RussianDualPosTest(unittest.TestCase):
    def test_exact_floors_recalculated(self):
        for r in ROWS:self.assertEqual(verified_russian_dual_pos(r,MODELS[r["scope"]],"noun"),r["F"])

    def test_wrong_tags_refused(self):
        r=deepcopy(ROWS[0]);r["typed_corpus_counts"][0]["original_loci"][0][1]="a"
        with self.assertRaises(ValueError):verified_russian_dual_pos(r,MODELS[r["scope"]],"noun")

    def test_cannot_inflate_unsupported_source(self):
        r=deepcopy(ROWS[0]);r["spelling_frequency_observations"][0]["ipm"][0]=.5
        with self.assertRaises(ValueError):verified_russian_dual_pos(r,MODELS[r["scope"]],"noun")

    def test_cannot_transfer_head(self):
        r=deepcopy(ROWS[0]);r["lexical_head"]=ROWS[1]["lexical_head"]
        with self.assertRaises(ValueError):verified_russian_dual_pos(r,MODELS[r["scope"]],"noun")

    def test_exact_verb_is_not_transferred_to_noun(self):
        r,=json.loads((ROOT/"stage643-russian-transport-verb-pos-floor.json").read_text())["rows"]
        m,=[a for a in json.loads((ROOT/"stage643-russian-editorial-branches-reviewed-models-03.json").read_text())["records"] if a["scope"]==r["scope"]]
        self.assertEqual(verified_russian_dual_pos(r,m,"verb"),r["F"])
        with self.assertRaises(ValueError):verified_russian_dual_pos(r,m,"noun")

if __name__=="__main__":unittest.main()
