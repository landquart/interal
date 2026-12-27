import copy
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from associative_candidate_selector import wilson
from apply_r105_causa import OUTSTANDING, RESOLVED, apply
from r75_ear_profile import build as build_ear, get as load_ranks
from r81_sexus_profile import build as build_sex
from r91_admit_spleen_family import profile as build_spleen
from r94_admit_hemat_atomically import make as build_blood
from r97_present_profiles import T1, T2, build as build_present
from reconstruct_r19_queue import reconstruct
from review_candidate_profiles import evaluate, persist


HERE = Path(__file__).resolve().parent


def published_json(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def published_inputs():
    ranks = load_ranks(HERE / 'r75-checked-ranks.json.gz')
    measurements = published_json('r81-national-measurements.json')
    early_sex, _ = build_sex(measurements, ranks)
    measurements['sex/en'] = published_json('r84-en-measurement.json')
    sex, _ = build_sex(measurements, ranks)
    return build_ear(ranks), early_sex, sex


def selector_tables(connection):
    # Mirror the three R75 tables used by the live reviewer. No lexical data in this fixture.
    runner = (HERE / 'r75_run_selector.py').read_text(encoding='utf-8')
    schema = runner.split('c.executescript("""', 1)[1]
    connection.executescript(schema.split('create table candidate_selector_blind_named', 1)[0])


class PublishedCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ear, cls.early_sex, cls.sex = published_inputs()

    def test_published_route_residue_replays_and_profiles_match(self):
        snapshot = reconstruct()
        self.assertEqual(snapshot, published_json('r106-r19-queue.json'))
        self.assertEqual(len(snapshot['counts']), 40)
        expected_routes = {(r['target'], r['source_language'], r['source_form'], tuple(r['original_source_ids']))
                           for r in snapshot['r105_open_routes']}
        review = evaluate(published_json('r106-r19-profiles.json'))
        reviewed_routes = set()
        votes = {}
        for item in review:
            case = item['case']
            route = case['r19_source']
            reviewed_routes.add((case['target'], route['donor_language'], route['donor_form'],
                                 tuple(route['source_ids'])))
            votes[case['target']] = item['whole_word_comparison']['maximum']
            self.assertEqual(item['result']['status'], 'verify_root_and_earlier_types')
        self.assertEqual(reviewed_routes, expected_routes)
        self.assertEqual(votes, {'00028651-n': 2, '01613294-n': 2, '06667317-n': 3, '08374049-n': 4})

    def test_whole_word_votes_require_one_anchor_and_exact_meaning(self):
        cases = published_json('r104-whole-word-cases.json')
        reviewed = {item['case']['target']: item for item in evaluate(cases)}
        for item in reviewed.values():
            self.assertEqual(item['whole_word_comparison']['maximum'], 4)
            self.assertEqual(item['result']['status'], 'verify_root_and_earlier_types')
        colony = reviewed['08374049-n']['whole_word_comparison']['votes_by_anchor']
        self.assertEqual(len(set().union(*colony.values())), 6)
        cause = next(case for case in cases if case['target'] == '06740402-n')
        german = next(row for row in cause['whole_word_panel']['forms'] if row['lang'] == 'de')
        german.update(exact_meaning=True, target='07326557-n')
        self.assertEqual(evaluate([cause])[0]['whole_word_comparison']['maximum'], 4)
        # Counterfactual tests the fifth vote. The published German reading stays unresolved.
        german['target'] = cause['target']
        self.assertEqual(evaluate([cause])[0]['result']['status'], 'earlier_type_3')

    def test_published_causa_resolution_is_exact_and_preserves_history(self):
        reviewed, = evaluate(published_json('r105-causa-review.json'))
        self.assertEqual(reviewed['whole_word_comparison']['votes_by_anchor']['causa'],
                         ['de', 'en', 'es', 'fr', 'it'])
        with tempfile.TemporaryDirectory() as directory:
            source, output = (Path(directory) / name for name in ('source.sqlite', 'reviewed.sqlite'))
            with sqlite3.connect(source) as connection:
                selector_tables(connection)
                connection.executescript("""
                    CREATE TABLE routes (
                        target_synset, donor_language, donor_form, source_ids, r20,
                        disposition, current_disposition, stage1_disposition, latest_disposition
                    );
                    CREATE VIEW current_candidate_source_disposition AS SELECT * FROM routes;
                """)
                connection.executemany('INSERT INTO routes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', (
                    ('06740402-n', 'la', 'causa', '[29796]', 0, '', '', '', OUTSTANDING),
                    ('07326557-n', 'la', 'causa', '[29796]', 0, '', '', '', 'R71'),
                    ('06740402-n', 'itc-ola', 'caussa', '[160234]', 0, '', '', '', 'R58'),
                    ('08374049-n', 'la', 'colōnia', '[43114]', 0, '', '', '', OUTSTANDING),
                ))
            original_bytes = source.read_bytes()
            self.assertEqual(apply(source, output), 1)
            self.assertEqual(source.read_bytes(), original_bytes)
            with sqlite3.connect(output) as connection:
                decisions = dict(connection.execute("""
                    SELECT target_synset || ':' || donor_form, latest_disposition
                    FROM current_candidate_source_disposition
                """))
                self.assertEqual(decisions, {'06740402-n:causa': RESOLVED, '07326557-n:causa': 'R71',
                                             '06740402-n:caussa': 'R58', '08374049-n:colōnia': OUTSTANDING})
                self.assertEqual(connection.execute('SELECT count(*) FROM candidate_selector_review_evidence').fetchone(),
                                 (2,))
            with self.assertRaises(FileExistsError):
                apply(source, output)

    def test_published_ordinary_and_hybrid(self):
        for case, expected in ((self.ear, ('ordinary', 0, 3)),
                               (self.sex, ('hybrid', 4, 1))):
            with self.subTest(case=case['id']):
                result = evaluate([case])[0]['result']
                self.assertEqual((result['status'], result['full'], result['nonfull_with_derivative']),
                                 expected)
        self.assertEqual(evaluate([self.early_sex])[0]['result']['status'], 'insufficient_evidence')

    def test_published_anatomical_cases(self):
        spleen, _ = build_spleen(load_ranks(HERE / 'r91-scoped-rank-receipts.json.gz'))
        blood, _ = build_blood(load_ranks(HERE / 'r94-verified-frequency.json.gz'))
        for case, expected in ((spleen, 4), (blood, 6)):
            with self.subTest(case=case['id']):
                result = evaluate([case])[0]['result']
                self.assertEqual((result['status'], result['nonfull_with_derivative']),
                                 ('ordinary', expected))

    def test_two_present_readings_share_forms_without_sharing_ipm(self):
        with sqlite3.connect(':memory:') as connection:
            connection.execute('CREATE TABLE selection_present_distinct_verbs (target, lang, lower_ipm)')
            for key, measurement in published_json('r96-present-national-measurements.json').items():
                target, lang = key.split(':')
                connection.execute('INSERT INTO selection_present_distinct_verbs VALUES (?, ?, ?)',
                                   (target, lang, measurement['lower']))
            for row in published_json('r64-national-receipts.json'):
                if row['t'] in (T1, T2) and row['pos'] == 'v' and row['l'] == 'fr':
                    lower = wilson(len(row['idx']), row['n'])[0] * row['M'] * 1e6 / row['N']
                    connection.execute('INSERT INTO selection_present_distinct_verbs VALUES (?, ?, ?)',
                                       (row['t'], row['l'], lower))
            introduction, _ = build_present(connection, T1)
            exposition, _ = build_present(connection, T2)
        profiles = {item['case']['target']: item['result'] for item in evaluate([introduction, exposition])}
        for profile in profiles.values():
            self.assertEqual((profile['status'], profile['nonfull_with_derivative']), ('ordinary', 4))
        self.assertEqual(profiles[T1]['countries']['en']['operands'], {'n': 'fail', 'v': 'unknown'})
        self.assertEqual(profiles[T2]['countries']['en']['operands'], {'n': 'fail', 'v': 'pass'})

    def test_dry_run_and_resumable_sqlite_review(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'review.sqlite'
            cases = Path(directory) / 'cases.json'
            connection = sqlite3.connect(path)
            try:
                connection.execute('PRAGMA foreign_keys=ON')
                selector_tables(connection)
                cases.write_text(json.dumps([self.early_sex, self.ear]), encoding='utf-8')
                command = [sys.executable, str(HERE / 'review_candidate_profiles.py'), str(cases)]
                previous = path.read_bytes()
                dry_run = subprocess.check_output(command, text=True)
                self.assertEqual(path.read_bytes(), previous)
                self.assertEqual(dry_run, subprocess.check_output(command + ['--write-to', str(path)], text=True))
                persist(connection, evaluate([self.sex]))
                # Restarting an earlier batch after the result advanced must not roll it back.
                persist(connection, json.loads(dry_run))
                self.assertEqual(dict(connection.execute('SELECT candidate, result FROM candidate_selector_result')),
                                 {self.ear['id']: 'ordinary', self.sex['id']: 'hybrid'})
                self.assertEqual(connection.execute('SELECT count(*) FROM candidate_selector_review_evidence').fetchone(),
                                 (3,))
                self.assertEqual(connection.execute('PRAGMA foreign_key_check').fetchall(), [])
                self.assertEqual(connection.execute('PRAGMA integrity_check').fetchone(), ('ok',))
            finally:
                connection.close()

    def test_conflicting_target_rolls_back_whole_batch(self):
        with sqlite3.connect(':memory:') as connection:
            connection.execute('PRAGMA foreign_keys=ON')
            selector_tables(connection)
            persist(connection, evaluate([self.sex]))
            wrong_target = copy.deepcopy(self.sex)
            wrong_target['target'] = 'another-sense'
            before = list(connection.iterdump())
            with self.assertRaisesRegex(ValueError, 'already belongs to'):
                persist(connection, evaluate([self.ear, wrong_target]))
            self.assertEqual(list(connection.iterdump()), before)
            reopened = copy.deepcopy(self.early_sex)
            reopened['countries']['de']['target'] = 'another-sense'
            with self.assertRaisesRegex(ValueError, 'already settled'):
                persist(connection, evaluate([reopened]))
            self.assertEqual(list(connection.iterdump()), before)


class R107StageOneAudit(unittest.TestCase):
    """Stage-1 classifier audit replay (R107). Self-contained expected block; no SQLite."""

    EXPECTED = {
        'r106': {'votes': {'00028651-n': 2, '01613294-n': 2, '06667317-n': 3, '08374049-n': 4},
                 'statuses': {t: 'verify_root_and_earlier_types' for t in
                              ('00028651-n', '01613294-n', '06667317-n', '08374049-n')}},
        'r104': {'votes': {'06740402-n': 4, '08374049-n': 4},
                 'statuses': {t: 'verify_root_and_earlier_types' for t in ('06740402-n', '08374049-n')}},
        'r105': {'causa_votes': ['de', 'en', 'es', 'fr', 'it'], 'confirmed': True},
        'boundary': {'codex_de_max_one_vote_per_anchor': True, 'colony_anchor_lang_union': 6,
                     'causa_counterfactual_other_sense_max': 4,
                     'causa_counterfactual_fifth_vote_status': 'earlier_type_3',
                     'spelling_variants_single_vote': True},
        'profile_matrix': {'DDDFFF': 'ordinary', 'FFFFDU': 'hybrid',
                           'FFFFFF': 'not_associative_on_current_complete_evidence',
                           'FFFFFU': 'insufficient_evidence',
                           'FFFFFX': 'not_associative_on_current_complete_evidence',
                           'FFFFFR': 'insufficient_evidence'},
        'frequency_guards': {'missing': 'unknown', 'n_2_999': 'fail', 'v_0_499': 'fail',
                             'n_3_0': 'unknown', 'wilson_n_partial': 'unknown', 'wilson_v_full': 'pass'},
        'cross_sense_guards': {'freq_other_target': 'unknown',
                               'freq_other_target_status': 'insufficient_evidence',
                               'deriv_other_lang_status': 'insufficient_evidence',
                               'exhaustion_other_target': 'primary_unknown',
                               'primary_member_other_scope_full': 3,
                               'earlier_type_other_target': 'ordinary'},
        'six_language_enforcement': 'raises',
        'certificate_conflict': 'raises',
    }

    def test_stage_one_replay_matches_recorded_audit(self):
        from replay_r107_audit import replay
        self.assertEqual(replay(), self.EXPECTED)

    def test_recorded_audit_registry_is_consistent(self):
        from replay_r107_audit import replay, published
        audit = published('r107-classifier-audit.json')
        self.assertEqual(audit['replay'], replay())
        self.assertTrue(all(c['status'] == 'verified' for c in audit['checks']))
        self.assertEqual(len(audit['checks']), 22)


if __name__ == '__main__':
    unittest.main()
