import gzip,hashlib,json,unittest
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED
from build_post_wave10_editorial_packet import LOCATORS,BLOCKERS,HEAD,INTEGRATION

ROOT=Path(__file__).parent
class PostWave10EditorialPacket(unittest.TestCase):
    def test_exact_cached_locators_and_approved_scopes(self):
        raw=(ROOT/'post_wave10_editorial_models.json').read_bytes(); p=json.loads(raw)
        pin=hashlib.sha256(raw).hexdigest(); self.assertIn(pin,APPROVED)
        self.assertEqual(p['head'],HEAD);self.assertEqual(p['integration_sha'],INTEGRATION)
        self.assertEqual(p['archival_blocker_input_sha256'],BLOCKERS)
        self.assertEqual(p['review_case_file_sha256'],hashlib.sha256((ROOT/'post_wave10_editorial_reviews.json').read_bytes()).hexdigest())
        with gzip.open(ROOT/'stage643-classical-batch-source-locators.jsonl.gz','rb') as f: data=f.read()
        self.assertEqual(hashlib.sha256(data).hexdigest(),LOCATORS)
        loc={r['scope']:r for r in map(json.loads,data.splitlines())}
        seen=set()
        for r in p['records']:
            self.assertNotIn(r['scope'],seen);seen.add(r['scope']);self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F'])
            c=loc[r['scope']];s=r['source'];a=c['pinned_native_articles'][0]
            self.assertEqual((r['word'],r['language'],r['family']),(c['word'],c['language'],c['family']))
            self.assertEqual(a['article'],[s['native_edition_sha256'],s['line'],s['raw_sha256']]);self.assertEqual(a['literal_archived_gloss_slots'],[s['slot']])
            self.assertEqual(c['latin_source_loci'],s['earlier_cached_loci']);self.assertEqual(c['latin_named_heads'],s['cached_latin_named_heads'])
            self.assertFalse(s['original_native_bytes_replayed']);self.assertFalse(s['original_latin_bytes_replayed'])
        self.assertEqual(seen,APPROVED[pin]);self.assertEqual(len(seen),p['bindings'])
        self.assertTrue(all(not p[x] for x in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry')))
        self.assertFalse(seen & {f'et11:membership:{r[0]}' for r in p['cohort_metadata']['holds']})
if __name__=='__main__':unittest.main()
