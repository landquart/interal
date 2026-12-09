import gzip,json,unittest,sqlite3
from pathlib import Path
from apply_correction import recalc,score,documented,validate,sha,IT
from decimal import Decimal
HERE=Path(__file__).parent
class MethodTests(unittest.TestCase):
 def test_average_before_log(self):
  f,c=recalc({"a":{"category":"subtitles"},"b":{"category":"subtitles"},"c":{"category":"web"}},{"a":[1,1],"b":[99,99],"c":[4,4]})
  self.assertAlmostEqual(f[0],(score(50)+score(4))/2)
  self.assertAlmostEqual(c["subtitles"]["mean_IPM"][0],50)
 def test_unknown_not_zero_or_missing_category(self):
  f,c=recalc({"a":{"category":"normative"},"b":{"category":"normative"},"c":{"category":"mixed"}},{"a":[0,None],"b":[3,3],"c":[0,0]})
  self.assertIsNone(c["normative"]["mean_IPM"][1])
  self.assertAlmostEqual(f[1],75)
  self.assertAlmostEqual(c["normative"]["weight"],.75)
 def test_ties_and_overlap(self):
  self.assertEqual(documented({"a":[2,4],"b":[4,5]})[1:],(["a","b"],None))
  self.assertEqual(documented({"a":[2,3.999],"b":[4,5]})[1:],(["b"],"b"))
 def test_source_roster(self):
  with self.assertRaises(ValueError):recalc({"a":{"category":"web"},"b":{"category":"normative"}},{"a":[0,0]})
 def test_score_saturation(self):
  self.assertEqual(score(300),100)
  self.assertEqual(score(301),100)
 def test_published_delta(self):
  a=json.loads((HERE/"source-audit.json").read_text())
  p=HERE/"corrections.jsonl.gz";self.assertEqual(sha(p),a["correction_sha256"])
  with gzip.open(p,"rt",encoding="utf-8") as f:rows=[json.loads(line) for line in f]
  self.assertEqual(len(rows),a["corrections"])
  self.assertEqual(len({(r["lexeme"],r["source"]) for r in rows}),len(rows))
  self.assertEqual(len({r["lexeme"] for r in rows}),2669)
  self.assertTrue(all(not r["proof"]["sense_IPM_certified"] for r in rows))
  self.assertEqual(sum(r["source"]==IT for r in rows),2315)
 def test_reject_bad_prior(self):
  with gzip.open(HERE/"corrections.jsonl.gz","rt",encoding="utf-8") as f:p=json.loads(next(f))
  with self.assertRaises(ValueError):validate(p,None,{}, {})
if __name__=="__main__":unittest.main()
