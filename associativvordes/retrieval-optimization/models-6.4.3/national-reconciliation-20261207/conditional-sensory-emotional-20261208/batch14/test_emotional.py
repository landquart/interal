import unittest
from pathlib import Path
from reconcile import build,load_refresh,SCRIPT_SHA256
class Rank(unittest.TestCase):
 def test_exact_emotional_pairs(self):
  p=Path(__file__).parent
  b=p/'../batch13/out-1.sqlite'; q=p/'../batch13/final-remaining.jsonl.gz'
  v=p/'../recover/pkg/v163/v163/integrate163.py'
  if not (b.exists() and q.exists() and v.exists()):self.skipTest('exact file inputs not available')
  rows,changes,leaders=build(b,q,load_refresh(v,SCRIPT_SHA256))
  self.assertEqual({x['reference'] for x in rows.values()},{'psychoemotional\tadj','socioemotional\tadj'})
  self.assertEqual({x['rank_ledger']['operation'] for x in rows.values()},{'restore_retired_comparison'})
  self.assertEqual(len(changes),2)
  self.assertEqual(leaders,{})
  self.assertTrue(all(not p['frequency_changed'] and not p['membership_admitted'] for p in rows.values()))
