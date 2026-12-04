import collections,gzip,json,pathlib,unittest
from apply_stage642_memberships import packet,digest,sha
HERE=pathlib.Path(__file__).parent
class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,e,d,_,_,_,_=packet(HERE);cls.d={x['id']:x for x in d};cls.e={x['id']:x for x in e};cls.p=json.loads(gzip.decompress((HERE/'stage642-identity-recovery.json.gz').read_bytes()));cls.r=json.loads((HERE/'stage642-identity-recovery-receipt.json').read_text())
    def test_exact_identity_coverage(self):
        b=self.p['family_bindings'];self.assertEqual(len(b),76);self.assertEqual({i for x in b for i in x['prior_decisions']},{i for i,x in self.d.items() if x['status']=='held_identity_conflict'});self.assertEqual(collections.Counter(x['status'] for x in b),{'admit_experimental':24,'retain_excluded_documentary_negative':46,'hold_boundary':6})
    def test_source_links(self):
        a=self.p['alias_bindings'];self.assertEqual({x['decision_id'] for x in a},{i for i,x in self.d.items() if x['status']=='held_existing_head_link'});self.assertEqual(len({x['source_reading_ref'] for x in a}),15);self.assertTrue(all(not x['new_membership'] and x['canonical_id'] is None for x in a));self.assertTrue(all(x['target_sense_id'] is None for x in a if x['relation']!='orthographic_variant'))
    def test_membership_authority(self):
        self.assertEqual({x['id'] for x in self.p['memberships']},{x['archive_id'] for x in self.p['family_bindings'] if x['status']=='admit_experimental'});self.assertTrue(all(x['frequency_state']==x['model_state']=='unassessed' and x['canonical_id'] is None and not x['production'] for x in self.p['memberships']));self.assertFalse(self.p['protected_labels_accessed']);self.assertFalse(self.p['production_changed'])
    def test_packet_pin(self):self.assertEqual(sha(HERE/'stage642-identity-recovery.json.gz'),self.r['packet_sha256'])
if __name__=='__main__':unittest.main()
