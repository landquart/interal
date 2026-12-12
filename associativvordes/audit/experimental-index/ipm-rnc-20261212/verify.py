import copy
import json
from pathlib import Path
import sqlite3
import sys
import unittest

from observations import PREVIOUS, SUPPLEMENT, NEW, OLD, INPUTS
from observations import absolute_total, fold, ipm, sha, verify_batch
from migrate import BASE, SOURCE, documented


class Capture(unittest.TestCase):
    def test_all_counter_forms(self):
        for text, value in (("1 пример", 1), ("2 примера", 2), ("5 примеров", 5),
                            ("296 754 примера", 296754), ("296\u00a0754 примера", 296754),
                            ("296\u202f754 примера", 296754), ("1,012,005 примеров", 1012005),
                            ("Результаты: 7 текстов, 41 пример", 41)):
            self.assertEqual(absolute_total(text), value)
        for text in ("примерно 296 754 примера", "5 примеров (случайная выборка)", "1 пример, 2 примера",
                     "неполный счётчик", "5.2 примера"):
            with self.assertRaises(ValueError):
                absolute_total(text)

    def test_checksums_and_controls(self):
        for p in (PREVIOUS, SUPPLEMENT):
            self.assertEqual(sha(p), INPUTS[p])
        data = json.loads(SUPPLEMENT.read_text())
        for batch in data["batches"] + data["pos_batches"]:
            verify_batch(batch)
        x = copy.deepcopy(data["batches"][0])
        x["response_total"] += 1
        with self.assertRaises(ValueError):
            verify_batch(x)
        x["response_total"] -= 1
        x["head_counts"][0] += 1
        x["head_counts"][1] -= 1
        with self.assertRaises(ValueError):
            verify_batch(x)
        self.assertEqual(fold("репортёр"), fold("репортер"))
        self.assertEqual(ipm(87), .204133)
        self.assertEqual(ipm(0), 0)
        for n in (None, True, 2.7, -1):
            with self.assertRaises(ValueError):
                ipm(n)

    def test_no_pruning_on_ties(self):
        self.assertEqual(documented({"a": [1, 2], "b": [0, 1]})[1:], (["a", "b"], None))
        self.assertEqual(documented({"a": [1, 2], "b": [0, .99999]})[1:], (["a"], "a"))


def audit(folder):
    receipt = json.loads((folder / "receipt.json").read_text())
    assert receipt["parent"] == BASE and not receipt["dry_run"]
    assert all(sha(folder / p) == s for p, s in receipt["files"].items())
    assert sha(folder / NEW) == SOURCE
    db = sqlite3.connect((folder / "index.sqlite").as_uri() + "?immutable=1&mode=ro", uri=True)
    try:
        one = lambda sql: db.execute(sql).fetchone()[0]
        assert db.execute("pragma foreign_key_check").fetchone() is None
        assert one("pragma integrity_check") == "ok"
        assert one("select count(*) from rnc_current_head") == 1740
        assert one("select count(*) from ipm_source") == 23
        assert one("select count(*) from ipm_source where language='ru' and category='normative'") == 1
        assert one("select id from ipm_source where language='ru' and category='normative'") == NEW
        assert one("select count(*) from rnc_current_membership where language='ru'") == 846
        assert one("select count(*) from rnc_current_model") == 4008
        assert one("select count(*) from rnc_revision_before where table_name='ipm_lexeme_source'") == 1740
        assert one("select count(*) from ipm_lexeme_source where ipm_upper is null") == 116
        assert one("select count(*) from ipm_lexeme_source where lexical_point_ipm is not null") == 6885
        assert one("select count(*) from ipm_lexeme where F_lower=F_upper") == 1
        # For each of 736 old slots verify the DB, not just generated output.
        items = [json.loads(s) for s in (folder / "original-736.jsonl").read_text().splitlines()]
        assert len(items) == len({(r["lexeme_id"], r["historical_source"]) for r in items}) == 736
        for obs in items:
            source = obs["source"]
            v = db.execute("select ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm,state from "
                           "ipm_lexeme_source where lexeme_id=? and source_id=?", (obs["lexeme_id"], source["id"])).fetchone()
            assert v == tuple(source[k] for k in ("lo", "hi", "point", "head", "status"))
            if obs["historical_source"] == OLD:
                assert source["id"] == NEW and v[1] is not None
                if v[2] == 0:
                    assert obs["observation"]["zero_control"] in (22, 23)
                if v[2]:
                    assert obs["observation"]["identity"]["lexeme"] == obs["lexeme_id"]
                    assert v[2] == ipm(obs["observation"]["grammar"]["count"])
            else:
                assert source["id"] == obs["historical_source"] and v[1] is None
        for line in (folder / "representatives.jsonl").read_text().splitlines():
            item = json.loads(line)
            possible = sorted(i for i, (_, high) in item["bounds"].items()
                              if not any(low > high for low, _ in item["bounds"].values()))
            assert item["possible"] == possible
            assert item["after"] == (possible[0] if len(possible) == 1 else None)
            assert not item["strict"] or all(x[-1] < item["floor"] for x in item["competitors"])
    finally:
        db.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("validation requires Python assertions")
    if len(sys.argv) > 1:
        audit(Path(sys.argv.pop()).resolve())
    unittest.main()
