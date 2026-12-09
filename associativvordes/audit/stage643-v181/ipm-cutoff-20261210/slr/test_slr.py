import unittest,gzip,json,sys
from pathlib import Path
from unittest.mock import Mock
from apply_slr import row
class Tests(unittest.TestCase):
 def test_patch(self):
  p=Path(__file__).parent
  with gzip.open(p/"bounds.jsonl.gz","rt") as f:rows=[json.loads(line) for line in f]
  self.assertEqual(len(rows),102)
  self.assertEqual(len({(r["lexeme"],r["source"]) for r in rows}),102)
  con=Mock()
  con.execute.return_value.fetchone.return_value=(1,)
  for r in rows:
   old=[*r["prior"],r["language"],r["word"],'{"conflicts":[]}']
   cfg={r["source"]:{"sha256":r["approved_sha256"]}}
   row(r,old,cfg,{},None,con)
   bad=dict(r,new=[0,0,0])
   with self.assertRaises(ValueError):row(bad,old,cfg,{},None,con)
if __name__=="__main__":unittest.main()
