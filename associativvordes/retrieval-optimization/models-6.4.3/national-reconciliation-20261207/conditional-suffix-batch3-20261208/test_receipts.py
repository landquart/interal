"""Independent checks for the applied conditional evidence receipt."""
import hashlib
import json
from pathlib import Path
import unittest

P = Path(__file__).parent

def read(name):
    return json.loads((P / name).read_text())

class ConditionalEvidence(unittest.TestCase):
    def test_exact_delta(self):
        a, r = read('audit.json'), read('replay.json')
        self.assertEqual(a['baseline_sha256'], '9677c985f29f089eab8f0c956a7afb5c0d5fbf9928aab20852ae6d8353d04108')
        self.assertEqual(a['baseline_sha256'], r['base_sha256'])
        self.assertEqual(a['output_sha256'], r['output_sha256'])
        self.assertTrue(r['exact_restore_verified'])
        self.assertNotEqual(a['baseline_sha256'], a['output_sha256'])
        self.assertEqual(hashlib.sha256((P / 'batch3.delta.gz').read_bytes()).hexdigest(),r['delta_sha256'])
        self.assertEqual(a['immutable_tables_checked'], 237)

    def test_scope_and_no_side_effects(self):
        a = read('audit.json')
        self.assertEqual(a['scope'], 'V163_conditional_only')
        keys = set()
        for identity, p in a['proofs'].items():
            scope = [p['language'], p['family'], p['reference'], p['source']]
            encoded = json.dumps(scope, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), identity)
            self.assertEqual(p['language'], 'en')
            self.assertEqual(p['formation_type'], 'later_suffix')
            self.assertTrue(p['attaching_element'].startswith('-'))
            self.assertNotEqual(p['first_component'], p['attaching_element'])
            for col in ('frequency_changed','rank_changed','membership_admitted'):
                self.assertIs(p[col], False)
            tagged = tuple(p['source'])
            self.assertNotIn(tagged,keys)
            keys.add(tagged)

    def test_residual_counts(self):
        a, q = read('audit.json'), read('queue-result.json')
        n = len(a['proofs'])
        self.assertGreater(n,0)
        self.assertEqual((q['conditional_only_initial'],q['conditional_only_prior'],q['proofs']), (397,378,n))
        self.assertEqual(q['remaining'], 378-n)
        self.assertEqual(sum(q['remaining_by_language'].values()), q['remaining'])
        self.assertEqual(q['remaining_by_language']['de'],14)
        self.assertIs(q['main_queue_updated'],False)


class ArchivedComparison(unittest.TestCase):
    def test_archived_scope_routed_without_changing_frequency_bounds(self):
        a,b,r = read('audit.json'),read('archive-audit.json'),read('archive-replay.json')
        self.assertEqual(a['output_sha256'],b['baseline_sha256'])
        self.assertEqual(b['baseline_sha256'],r['base_sha256'])
        self.assertEqual(b['output_sha256'],r['output_sha256'])
        self.assertEqual(hashlib.sha256((P/'archive.delta.gz').read_bytes()).hexdigest(),r['delta_sha256'])
        self.assertEqual(b['original_tables_audited'],238)
        self.assertEqual(b['changed_rank_models'],1)
        p, = b['proofs'].values()
        self.assertEqual(p['reference'],'accompanier\tnoun')
        self.assertTrue(p['rank_changed'])
        self.assertFalse(p['frequency_changed'])
        self.assertFalse(p['membership_admitted'])
        self.assertEqual(p['ledger']['exact_unchanged_frequency_record'],['external','accompanier\tnoun',66.69565775788807,33.68255706470487])
        self.assertEqual({x['rank_table'] for x in p['ledger']['changes']},{'stage643_model_rank','stage643_working_rank'})
        self.assertTrue(all(x['old_strict_recorded_representative']==x['new_strict_recorded_representative'] for x in p['ledger']['changes']))

    def test_final_residual(self):
        q, f = read('queue-result.json'),read('final-queue-result.json')
        self.assertEqual(f['remaining'], q['remaining'] - 1)
        self.assertEqual(f['proofs'], q['proofs'] + 1)
        self.assertEqual(f['remaining_by_language']['en'],q['remaining_by_language']['en'] - 1)
        self.assertEqual(f['remaining_by_language']['de'],q['remaining_by_language']['de'])
        self.assertIs(f['main_queue_updated'],False)

if __name__ == '__main__':
    unittest.main()
