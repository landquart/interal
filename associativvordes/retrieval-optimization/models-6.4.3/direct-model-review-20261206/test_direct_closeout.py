import gzip,json,sqlite3,sys,unittest,hashlib,itertools
from pathlib import Path
from review_and_rank_f import winners
class TestDirect(unittest.TestCase):
 def test_strict_winner(self):
  self.assertEqual(winners({'a':(30,40),'b':(10,29)}),(['a'],'a'))
  self.assertEqual(winners({'a':(30,40),'b':(10,30)}),(['a','b'],None))
  self.assertEqual(winners({'a':(0,100)}),(['a'],'a'))
  self.assertEqual(winners({}), ([],None))
 def test_review(self):
  r=[json.loads(l) for l in gzip.open(OUT/'model-review.jsonl.gz','rt')];self.assertEqual(len(r),86);self.assertEqual(len({x['scope'] for x in r}),86)
  self.assertTrue(all(x['membership_unchanged'] and x['source_IPM_unchanged'] for x in r));self.assertTrue(all(x['source_evidence'] for x in r))
  self.assertEqual(sum(x['status']=='documented_binding_applied' for x in r),3)
  self.assertEqual(sum(x['status']=='documented_historical_alternatives' for x in r),47)
  self.assertFalse(any(x['status']=='unresolved_exact_formation' for x in r))
 def test_sqlite(self):
  with sqlite3.connect(OUT/'index.sqlite') as c, sqlite3.connect(BASE) as b:
   self.assertEqual(c.execute('pragma integrity_check').fetchall(),[('ok',)])
   self.assertEqual(c.execute('pragma foreign_key_check').fetchall(),[])
   self.assertEqual(c.execute('select count(*) from binding').fetchone()[0],8154)
   self.assertEqual(c.execute('select count(*) from direct_model_review').fetchone()[0],86)
   self.assertEqual(c.execute('select count(*) from direct_preferred_model').fetchone()[0],5)
   for t in ('residual','owner_model_resolution','intake_identity','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source','suspended_experimental_binding'):
    n=len(c.execute('pragma table_info('+t+')').fetchall());sql='select * from '+t+' order by '+','.join(map(str,range(1,n+1)))
    self.assertTrue(all(x==y for x,y in itertools.zip_longest(c.execute(sql),b.execute(sql),fillvalue=object())),t)
 def test_rank(self):
  rank=[json.loads(l) for l in gzip.open(OUT/'F-only-representatives.jsonl.gz','rt')];self.assertEqual(len(rank),3695)
  for x in rank:
   cs={z['lexeme']:z['F'] for z in x['documented_candidates']};p,w=winners(cs)
   self.assertEqual(p,x['possible_documented_representatives']);self.assertEqual(w,x['documented_representative']);self.assertFalse(x['coverage_complete'])
   if x['strict_representative_within_documented_and_recorded_residual_pool']:
    self.assertTrue(w and not x['open_internal_competitors'] and not x['open_prior_competitors'])
  self.assertEqual(sum(bool(x['documented_representative']) for x in rank),2026)
  self.assertEqual(sum(bool(x['strict_representative_within_documented_and_recorded_residual_pool']) for x in rank),1703)
  self.assertEqual(sum(bool(x['captured_representative_with_previous_coverage']) for x in rank),186)
 def test_scenarios(self):
  r=[json.loads(l) for l in gzip.open(OUT/'F-only-scenarios.jsonl.gz','rt')];self.assertEqual(len(r),94);self.assertTrue(all(x['conditional_only'] for x in r))
  h=json.loads((OUT/'heritage-F-only.json').read_text());self.assertEqual(set(h),{'preferred','alternative','thll_verbal_route'});self.assertEqual(len(h['preferred']),2);self.assertEqual(len(h['alternative']),1)
  self.assertFalse(json.loads((OUT/'receipt.json').read_text())['stage_completed'])
if __name__=='__main__':
 OUT=Path(sys.argv.pop(1));BASE=Path(sys.argv.pop(1));unittest.main()
