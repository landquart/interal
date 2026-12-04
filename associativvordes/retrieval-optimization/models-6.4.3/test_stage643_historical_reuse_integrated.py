"""Verify the full transferred packet and immutable model/scope locks."""
import base64,gzip,hashlib,json,unittest
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED
HERE=Path(__file__).parent
PIN='b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc'
class HistoricalIntegration(unittest.TestCase):
    def setUp(self):
        raw=gzip.decompress(base64.b64decode((HERE/'stage643-historical-reuse-integrated-models.json.gz.b64.txt').read_text()))
        self.assertEqual(hashlib.sha256(raw).hexdigest(),PIN);self.packet=json.loads(raw)
    def test_exact_scope_inventory(self):
        rows=self.packet['records'];ids={r['scope'] for r in rows}
        self.assertEqual(ids,APPROVED[PIN]);self.assertEqual(len(ids),len(rows));self.assertEqual(len(rows),32)
        self.assertEqual(self.packet['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
    def test_no_production_or_frequency_change(self):
        for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(self.packet[k])
        for r in self.packet['records']:
            self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope')
            self.assertNotEqual(r['role'],'base');self.assertTrue(r['source']['target_evidence'])
            self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'))
            self.assertTrue(r['source']['owner_final_national_model_unchanged'])
    def test_parent_model_and_component_pins(self):
        for r in self.packet['records']:
            s=r['source'];name,pin=s['parent_packet_pin'];p=HERE/name
            raw=p.read_bytes()
            if name.endswith('.gz'):
                raw=gzip.decompress(raw);rows=list(map(json.loads,raw.splitlines()))
            else:rows=json.loads(raw)['records']
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            parent=next(x for x in rows if x['scope']==s['parent_scope'])
            for k in ('documented_model','documented_first_component','family','language'):self.assertEqual(parent[k],r[k])
            self.assertEqual(parent['word'],s['parent_word'])
