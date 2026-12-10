"""Proof pin, equality, unknown-rival and cross-projection regression tests."""
import json,sys,unittest
from pathlib import Path
from compile import FLAT,POOL,RANKS,WEB,compile,normal,keys,ro
DB,PROOF=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(PROOF.read_text())
T,MODEL=RANKS[0],y['models'][0]['model']
class Overlay:
 def __init__(self,db,fn):self.db=db;self.fn=fn
 def execute(self,q,a=()):
  rs=self.db.execute(q,a)
  if a==(MODEL,) and f'FROM {T} WHERE' in q or a==(T,MODEL) and f'FROM {POOL} WHERE' in q:
   d=json.loads(rs.fetchone()[0]);self.fn(q,d)
   class Rows:
    def fetchall(self):return [(json.dumps(d),)]
   return Rows()
  return rs
class Guards(unittest.TestCase):
 def setUp(self):self.db=ro(DB)
 def tearDown(self):self.db.close()
 def test_full_replay(self):
  self.assertEqual(compile(self.db,y['native']),y)
 def test_lookups_are_not_a_replaceable_heuristic(self):
  d=dict(y['native'],lookup_sha256='0'*64)
  with self.assertRaisesRegex(ValueError,'source evidence'):compile(self.db,d)
 def test_missing_source_target_blocks(self):
  d=dict(y['native'],targets=dict(y['native']['targets']))
  del d['targets'][next(iter(FLAT))]
  with self.assertRaisesRegex(ValueError,'source evidence'):compile(self.db,d)
 def test_truncating_the_recorded_upper_is_rejected(self):
  d=json.loads(json.dumps(y['native']))
  d['targets'][next(iter(FLAT))]['upper'][WEB]=0.000001
  with self.assertRaisesRegex(ValueError,'source upper not evidenced'):compile(self.db,d)
 def test_an_equal_unclassified_rival_prevents_both_projections(self):
  def change(q,d):
   f=y['models'][0]['F'][0]
   if POOL in q:d['recorded_competitors'].append(['external','equally_frequent',f,f])
   else:d['open_external_competitors'].append(['equally_frequent',f])
  q=compile(Overlay(self.db,change),y['native'])
  self.assertNotIn(MODEL,{z['model'] for z in q['models']})
 def test_unsettled_internal_rival_prevents_both_projections(self):
  def change(q,d):
   if POOL not in q:d['open_internal_competitors'].append(['not-closed',100])
  q=compile(Overlay(self.db,change),y['native'])
  self.assertNotIn(MODEL,{z['model'] for z in q['models']})
 def test_spellings_do_not_depend_on_case_or_umlaut_encoding(self):
  for src,k in [('LOKOMOTIV-FÜHRERINNEN','lokomotivführerin'),('ERDOELFRACTION','erdölfraktion'),('domäne Geostationärer','geostationär')]:
   self.assertIn(k,keys(normal(src)))
if __name__=='__main__':unittest.main()
