import copy
import gzip
import json
import tempfile
import unittest
from pathlib import Path
import heritage_adjudication as h

class HeritageAdjudicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = h.load(Path(__file__).with_name("owner-model-review.jsonl.gz"))

    def test_exact_scope_and_preservation(self):
        for scenario, (model, component) in h.MODELS.items():
            original = copy.deepcopy(self.rows)
            result = h.adjudicate(self.rows, scenario)
            self.assertEqual(self.rows, original)
            self.assertEqual(len(result), 39)
            changed = [(x,y) for x,y in zip(original,result) if x != y]
            self.assertEqual(len(changed), 1)
            old, new = changed[0]
            self.assertEqual(new["scope"], h.SCOPE)
            self.assertEqual(new["documented_model"], model)
            self.assertEqual(new["documented_first_component"], component)
            for k in ("lexeme", "sense", "family", "language", "frequency_F", "alternative_models", "owner_decision", "archive_membership_id"):
                self.assertEqual(old[k], new[k], k)
            self.assertTrue(new["scenario_only"])
            self.assertFalse(new["unique_historical_branch_certified"])
            self.assertFalse(new["global_certified"])

    def test_no_double_count(self):
        a,b = [h.adjudicate(self.rows,s) for s in h.MODELS]
        for rows in (a,b):
            self.assertEqual(len({r["scope"] for r in rows}),39)
            self.assertEqual(sum(r["scope"] == h.SCOPE for r in rows),1)
        self.assertNotEqual(next(r["documented_model"] for r in a if r["scope"]==h.SCOPE),
                            next(r["documented_model"] for r in b if r["scope"]==h.SCOPE))

    def test_reject_drift(self):
        rows=copy.deepcopy(self.rows)
        next(r for r in rows if r["scope"]==h.SCOPE)["sense"]="invalid"
        with self.assertRaises(ValueError):
            h.adjudicate(rows,"preferred")
        with self.assertRaises(ValueError):
            h.adjudicate(self.rows[:-1],"preferred")
        with self.assertRaises(ValueError):
            h.adjudicate(self.rows,"both")

    def test_source_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"corrupted.gz"
            p.write_bytes(gzip.compress(b"{}\n"))
            with self.assertRaises(ValueError):
                h.load(p)

    def test_decision_not_certified(self):
        d=h.decision(self.rows)
        for k in ("unique_historical_branch_certified", "global_certified", "membership_changed", "frequency_changed", "production_changed"):
            self.assertFalse(d[k],k)
        self.assertNotEqual(d["preferred_model"],d["alternative_model"])

if __name__=="__main__":
    unittest.main()
