import base64,gzip,hashlib,json,unittest
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED
HERE=Path(__file__).parent
PACKETS=(('stage643-historical-reuse-integrated-models.json','b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc',32),('stage643-historical-priority-integrated-models.json','1f5ba6eea1d6a13f34e4be01ebb107ad4e5092759ff308d5e1eac81fbabfe8bb',16))
class HistoricalIntegration(unittest.TestCase):
 def test_packets(self):
  all_ids=set()
  for name,pin,count in PACKETS:
   raw=gzip.decompress(base64.b64decode((HERE/(name+'.gz.b64.txt')).read_text()));self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows}
   self.assertEqual(ids,APPROVED[pin]);self.assertEqual(len(ids),len(rows));self.assertEqual(len(rows),count);self.assertFalse(ids&all_ids);all_ids.update(ids)
   self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
   for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
   for r in rows:
    self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertNotEqual(r['role'],'base');self.assertTrue(r['source']['target_evidence']);self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'));self.assertTrue(r['source']['owner_final_national_model_unchanged'])
    s=r['source'];pn,pp=s['parent_packet_pin'];b=(HERE/pn).read_bytes()
    if pn.endswith('.gz'):b=gzip.decompress(b);parents=list(map(json.loads,b.splitlines()))
    else:parents=json.loads(b)['records']
    self.assertEqual(hashlib.sha256(b).hexdigest(),pp);parent=next(x for x in parents if x['scope']==s['parent_scope'])
    for k in ('documented_model','documented_first_component','family','language'):self.assertEqual(parent[k],r[k])
    self.assertEqual(parent['word'],s['parent_word'])
  self.assertEqual(len(all_ids),48)
 def test_final_state(self):
  raw=gzip.decompress(base64.b64decode((HERE/'stage643-historical-final-state.json.gz.b64.txt').read_text()))
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'b4626a322ddc546161eb686ef2a87ecfa8231aa1ef42cce4f4cb893e86dc87ff')
  d=json.loads(raw);self.assertFalse(d['production_changed']);self.assertFalse(d['exhaustive_historical_research_complete'])
  self.assertEqual(d['delta']['exact_bindings_added'],48);self.assertEqual(d['delta']['formation_to_frequency'],19)
  self.assertEqual(len(d['active_route_to_scope_links']),d['queue']['active_routes'])
  self.assertEqual(sum(d['queue']['active_route_states'].values()),d['queue']['active_routes'])
  self.assertEqual(len(d['priorities']['all_comparisons']),19)
