import unittest,json,gzip,hashlib,os
from pathlib import Path
from zipfile import ZipFile
from scope_guard import component_role
from guard_overlay import load_guard,attach_guard
ROOT=Path(__file__).parent
ZIP=Path(os.environ.get('STAGE641_GUARD_ARCHIVE',ROOT/'guard641.zip'))
class GuardTest(unittest.TestCase):
 def test_role(self):
  for name,args,term,expected in [('prefix',{'2':'omo','3':'zigote'},'omo','bound'),('prefix',{'2':'re','3':'faire'},'faire','free'),('suffix',{'2':'pane','3':'are'},'are','bound'),('suffix',{'2':'pane','3':'are'},'pane','free'),('confix',{'2':'omo','3':'logia'},'omo','bound'),('af',{'2':'misurare','3':'-zione'},'misurare','free')]:
   self.assertEqual(component_role({'name':name,'args':args},[{'term':term,'relation':name}]),expected)
 def test_receipts(self):
  with ZipFile(ZIP) as z:
   a=json.loads(z.read('guard1/receipt.json'));b=json.loads(z.read('guard2/receipt.json'));self.assertEqual(a['output_pins'],b['output_pins']);self.assertEqual(sum(a['seed_states'].values()),552)
   for n,h in a['output_pins'].items():
    if 'guard1/'+n in z.namelist():self.assertEqual(hashlib.sha256(z.read('guard1/'+n)).hexdigest(),h)
   rows=list(map(json.loads,z.read('guard1/all800-guarded.jsonl').splitlines()));self.assertEqual(len(rows),800);self.assertEqual(len({r['id'] for r in rows}),800);self.assertEqual(sum(r['remaining_after_guarded_primary'] for r in rows),556);self.assertEqual(sum(r['remaining_after_guarded_extended'] for r in rows),543);self.assertFalse(any(r['membership_changed'] or (r['owner_excluded'] and r['guarded_typed_new']) for r in rows));self.assertIsNone(a['scientific_false_positive_rate'])
   seeds=list(map(json.loads,z.read('guard1/seed-audit.jsonl').splitlines()));self.assertEqual(len(seeds),552);bad=[s for s in seeds if s['query']=='et11:element:homo' and s['language']=='la' and s['word']=='homo'];self.assertTrue(bad);self.assertTrue(all(s['state'] not in ('exact_source_head','documented_full_form') for s in bad))
 def test_overlay(self):
  o=load_guard(ZIP);self.assertEqual(len(o),10)
  for k in o:
   before={'scope_resolution':{'status':'owner_excluded'}};after=attach_guard(before,o,*k);self.assertEqual(before['scope_resolution'],after['scope_resolution']);self.assertEqual(after['root_guarded_spelling_candidate']['status'],'candidate_only');self.assertNotIn('root_guarded_spelling_candidate',before)
  self.assertNotIn(('et11:element:homo','it','omologia'),o);self.assertNotIn(('et11:element:homo','it','omozigote'),o)
if __name__=='__main__':unittest.main()
