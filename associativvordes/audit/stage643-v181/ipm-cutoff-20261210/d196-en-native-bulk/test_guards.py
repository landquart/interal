import json,sys,unittest
from pathlib import Path
from verify import compile,envelopes,ro,RANKS,POOL,WEB
from source import FLAT,keys,normal,sub_id
db,p=map(Path,sys.argv[1:]);sys.argv=sys.argv[:1]
y=json.loads(p.read_text())
T,MODEL=RANKS[0],y['models'][0]['model']
class Overlay:
 def __init__(self,db,fn):self.db=db;self.fn=fn
 def execute(self,q,a=()):
  rs=self.db.execute(q,a)
  if (a==(MODEL,) and f'FROM {T} WHERE' in q) or (a==(T,MODEL) and f'FROM {POOL} WHERE' in q):
   d=json.loads(rs.fetchone()[0]);self.fn(q,d)
   class Rows:
    def fetchall(self):return [(json.dumps(d),)]
   return Rows()
  return rs
class Guards(unittest.TestCase):
 def setUp(self):self.db=ro(db)
 def tearDown(self):self.db.close()
 def test_full_real_proof(self):
  self.assertEqual(compile(self.db,y['native']),y)
 def test_all_head_spellings_pass_own_conservative_pattern(self):
  self.assertTrue(all(k in keys(normal(k)) for k in FLAT))
 def test_missing_native_source_is_not_silently_removed(self):
  with self.assertRaisesRegex(ValueError,'source roster'):envelopes(self.db,y['native'][:-1])
 def test_tied_unclassified_edge_disallows_both_projections(self):
  def change(q,d):
   f=y['models'][0]['F'][0]
   if POOL in q:d['recorded_competitors'].append(['external','equally_frequent',f,f])
   else:d['open_external_competitors'].append(['equally_frequent',f])
  q=compile(Overlay(self.db,change),y['native'])
  self.assertNotIn(MODEL,{z['model'] for z in q['models']})
if __name__=='__main__':unittest.main()
