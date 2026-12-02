import json,unittest,hashlib,collections,os
from pathlib import Path
from zipfile import ZipFile
from full_replay import matches_pattern,term_occurs
from overlay import load_overlay,attach_overlay
ROOT=Path(__file__).parent
ZIP=Path(os.environ.get('STAGE641_CLOSURE_ARCHIVE',ROOT/'closure641.zip'))
class ClosureTest(unittest.TestCase):
 def test_no_substring(self):
  self.assertFalse(term_occurs('pan','companion'));self.assertTrue(term_occurs('pan','un pan'));self.assertTrue(matches_pattern('panificar','pan','^(.+)ificar$'));self.assertFalse(matches_pattern('companion','pan','^(.+)ificar$'))
 def test_pins(self):
  with ZipFile(ZIP) as z:
   for folder in ('run1','hist1','consolidated'):
    r=json.loads(z.read(folder+'/receipt.json'))
    for n,h in r['output_pins'].items():self.assertEqual(hashlib.sha256(z.read(folder+'/'+n)).hexdigest(),h)
 def test_scopes_and_exclusions(self):
  with ZipFile(ZIP) as z:
   rows=list(map(json.loads,z.read('consolidated/all800.jsonl').splitlines()));r=json.loads(z.read('consolidated/receipt.json'));p=list(map(json.loads,z.read('consolidated/provisional45.jsonl').splitlines()))
  self.assertEqual(len(rows),800);self.assertEqual(len({x['id'] for x in rows}),800);self.assertEqual(len(p),45);self.assertTrue(all(x['lexeme_id'] and x['sense_id'] and not x['membership_changed'] for x in rows+p));self.assertEqual(sum(x['owner_excluded'] for x in rows),13);self.assertFalse(any(x['owner_excluded'] and (x['primary_new_route'] or x['extended_new_route']) for x in rows));self.assertEqual(sum(x['primary_new_route'] for x in rows),45);self.assertEqual(sum(x['extended_new_route'] for x in rows),13);self.assertEqual(sum(x['remaining_after_extended'] for x in rows),544);self.assertEqual(r['totals']['extended'],6564);self.assertIsNone(r['scientific_false_positive_rate']);self.assertFalse(r['independent_test_used']);self.assertFalse(r['production_changed'])
 def test_overlay_authority_invariant(self):
  overlay=load_overlay(ZIP);self.assertEqual(len(overlay),2727);self.assertEqual(sum(r['tier']=='primary' for r in overlay.values()),2702)
  for k in overlay:
   original={'scope_resolution':{'status':'owner_excluded'},'owner_scope_decisions':[{'status':'excluded'}]};result=attach_overlay(original,overlay,*k);self.assertEqual(result['scope_resolution'],original['scope_resolution']);self.assertEqual(result['owner_scope_decisions'],original['owner_scope_decisions']);self.assertEqual(result['supplementary_spelling_candidate']['status'],'candidate_only');self.assertNotIn('supplementary_spelling_candidate',original)
 def test_full_source(self):
  with ZipFile(ZIP) as z:r=json.loads(z.read('run1/receipt.json'));a=json.loads(z.read('snapshot-audit.json'))
  self.assertEqual(sum(v for k,v in r['row_counts'].items() if k.endswith(':rows')),2802615);self.assertTrue(r['full_glemm_scan']);self.assertFalse(r['full_wiktextract_scan']);self.assertTrue(all(v['integrity']==['ok'] and v['foreign_key_errors']==0 for v in a['integrity'].values()));self.assertTrue(a['pairs_disjoint'])
if __name__=='__main__':unittest.main()
