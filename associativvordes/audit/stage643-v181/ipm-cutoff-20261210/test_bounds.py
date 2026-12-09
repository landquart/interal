import unittest, gzip, json, pathlib
from cutoff_rules import *
from apply_bounds import validate
class CutoffTests(unittest.TestCase):
 def test_normalization(self):
  self.assertEqual(normal(" (ÄPFEL.) "),"äpfel")
  self.assertEqual(broad("ÄPFEL"),"apfel")
  self.assertTrue(eligible("de","äpfel"))
  self.assertFalse(eligible("en","café"))
  self.assertFalse(eligible("en","scope (gloss)"))
 def test_source_rows(self):
  p=pathlib.Path(__file__).parent
  with gzip.open(p/"bounds.jsonl.gz","rt") as f: rows=[json.loads(line) for line in f]
  self.assertEqual(len(rows),678)
  self.assertEqual(len({(r["lexeme"],r["source"]) for r in rows}),678)
  for r in rows:
   manifest={r["source"]:{"adapted_sha256":r["approved_sha256"],"sha256":r["original_sha256"]}}
   old=[*r["prior"],r["language"],r["word"]]
   validate(r,old,{"sha256":r["approved_sha256"]},manifest)
   bad=dict(r,new=[0,0,0])
   with self.assertRaises(ValueError):validate(bad,old,{"sha256":r["approved_sha256"]},manifest)
if __name__=="__main__":unittest.main()
