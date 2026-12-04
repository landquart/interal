import gzip
import json
from pathlib import Path
import sqlite3
import unittest

from apply_stage642_boundary_and_intake import READINGS, archive_scope, raw_reading
from apply_stage642_memberships import digest


HERE = Path(__file__).parent


class PostGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.delta = json.loads(gzip.decompress((HERE / 'stage642-postgate-delta.json.gz').read_bytes()))
        cls.baseline = json.loads((HERE / 'stage642-gate-v2-delta.json').read_bytes())

    def test_partial_exact_scope_apply(self):
        receipt = self.delta['receipt']
        self.assertEqual(receipt['active_experimental_memberships'], 1919)
        self.assertEqual(receipt['intake_pairs_still_unresolved'], 165)
        self.assertEqual(receipt['independent_scope_results_applied'], 0)
        self.assertFalse(receipt['complete'])
        self.assertFalse(receipt['production'])
        members = self.delta['memberships']
        self.assertEqual({m['id'] for m in members}, {f'et11:membership:{n}' for n in (*READINGS, 13161)})
        for membership in members:
            self.assertFalse(membership['production'])
            self.assertIsNone(membership['canonical_id'])
            self.assertEqual(membership['model_state'], 'unassessed')
            self.assertEqual(membership['frequency_state'], 'unassessed')
        for evidence in self.delta['evidence']:
            self.assertEqual('s642:post-gate-evidence:' + digest(evidence['record']), evidence['id'])

    def test_nine_owner_bans_attach_to_frozen_routes(self):
        held = {(r['query'], r['language'], r['word']): r for r in self.baseline['prior_gate_crosswalk'] if not r['links']}
        negatives = [r for r in self.delta['intake_reviews'] if r['status'] == 'owner_excluded_exact_reading']
        self.assertEqual({r['word'] for r in negatives}, {'Höllentempo', 'Temposchwelle', 'Temposünder',
                         'Tempoverschärfung', 'hacible', 'tejerse', 'harropea', 'herropea', 'reja'})
        for row in negatives:
            old = held[row['query'], row['language'], row['word']]
            for loc in row['source_loci']:
                self.assertIn(loc[:4], old['normalized_original_article_locators'])
            self.assertEqual([loc[4] for loc in row['source_loci']], [0, 1] if row['word'] == 'reja' else [0])
            self.assertTrue(row['remaining_senses_not_certified'])

    def test_owner_scope_and_appliance_condition(self):
        reviews = {r['scope']['id']: r for r in self.delta['boundary_reviews']}
        self.assertEqual(len(reviews), 5)
        animal = reviews['et11:membership:13161']
        self.assertEqual(animal['status'], 'admitted_owner_authority')
        self.assertEqual(animal['owner_record']['owner_decision'], 'accept')
        machine = reviews['et11:membership:13037']
        self.assertEqual(machine['status'], 'held_composite_scope_partial_replacement')
        self.assertEqual(machine['owner_record']['owner_decision'], 'accept_only_if_dictionary_attests_exact_reading')
        self.assertNotIn('membership_id', machine)

    def test_independent_scope_fails_closed(self):
        with sqlite3.connect(':memory:') as db:
            db.execute('''CREATE TABLE archival_diagnostic(id, family, language, word, lexeme_id,
                sense_id, model_id, status, payload, split)''')
            db.execute("INSERT INTO archival_diagnostic(id, split) VALUES ('et11:membership:1','internal_validation')")
            with self.assertRaisesRegex(ValueError, 'Development identity missing'):
                archive_scope(db, 1)

    def test_raw_reading_rejects_spelling_only_and_wrong_digest(self):
        m = next(e['record'] for e in self.delta['evidence'] if e['record']['scope']['id'] == 'et11:membership:5823')
        scope, route = m['scope'], m['source_locus']
        wrong = {'lang_code': 'de', 'word': scope['word'], 'senses': [{'glosses': ['a different reading']}],
                 'etymology_text': 'Labor + -ant'}
        gate = {'normalized_original_article_locators': [route[:4]]}
        with self.assertRaisesRegex(ValueError, 'Original route mismatch'):
            raw_reading(scope, route[2], 0, gate, {('de', route[2]): (wrong, {'wrong hash'}, None)})
        with self.assertRaisesRegex(ValueError, 'Archived reading or etymology mismatch'):
            raw_reading(scope, route[2], 0, gate, {('de', route[2]): (wrong, {route[3]}, None)})


if __name__ == '__main__':
    unittest.main()
