"""Synthetic mechanics only. No evaluation fixture is a linguistic label."""
import json
from pathlib import Path
import tempfile
import unittest

from artifacts import atomic, checkpoint
from evaluate import assess, ref, scope_index, scoped_discovery, summarize, validate
from experiment import compare
from inputs import SCHEMA, canonical
from methodology import check_trace


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.queries = {'q': {'language': 'en'}}
        self.cases = {}
        for i, label in enumerate(('confirmed', 'confirmed', 'rejected', 'rejected', 'insufficient_evidence')):
            self.cases[str(i)] = dict(id=str(i), family_id='f', query_id='q', language='en', lexeme_id=f'l{i}',
                sense_id=f's{i}', lemma='same spelling', label=label, tier='fixture', element_kind='root', classes=[], evidence=[])
        self.data = {'schema': SCHEMA, 'mode': 'development',
            'algorithm': {'id': 'fixture', 'version': '1', 'configuration': {}},
            'capabilities': {'membership': True, 'candidate_carrier': True},
            'queries': [{'id': 'q', 'status': 'completed', 'candidates': [{'word': 'same spelling'}]}],
            'scoped_predictions': []}

    def add(self, *items):
        self.data['scoped_predictions'] = [
            dict(family_id=family, language='en', lexeme_id=f'l{i}', sense_id=f's{i}', status=status, evidence=['locator'])
            for i, family, status in items]

    def evaluate(self):
        captured = validate(self.data, self.queries, 'development')
        return assess(self.cases, self.queries, captured, self.data, {})

    def test_counts_and_abstention(self):
        self.add((0, 'f', 'confirmed'), (2, 'f', 'confirmed'), (3, 'f', 'rejected'), (4, 'f', 'confirmed'))
        observations, errors, _, _, _ = self.evaluate()
        score = summarize(observations, True)['membership']
        m = score['known_inclusion']
        self.assertEqual(tuple(m[k] for k in ('TP', 'FP', 'FN', 'TN')), (1, 1, 1, 1))
        self.assertEqual(tuple(m[k] for k in ('precision', 'recall', 'F1')), (.5, .5, .5))
        self.assertEqual(score['unjudged_confirmed'], 1)
        self.assertEqual(score['explicit_reject_TN'], 1)
        self.assertEqual([e['class'] for e in errors], ['membership_not_confirmed', 'false_membership'])

    def test_discovery_separates_scoped_channels(self):
        q = {'q': {'family_id': 'f', 'language': 'en'}}
        answers = {'q': {'candidates': [
            {'lexeme_id': 'l0', 'sense_id': 's0', 'channel': 'exact'},
            {'lexeme_id': 'l0', 'sense_id': 's0', 'channel': 'graph'},
            {'lexeme_id': 'l1', 'sense_id': 's1', 'channel': 'graph'},
            {'lexeme_id': 'l2', 'channel': 'exact'},
        ]}}
        scores = scoped_discovery(self.cases, q, answers, {}, True)
        self.assertEqual(scores['union_recall'], 1)
        self.assertEqual(scores['channels']['graph']['unique_known'], 1)
        self.assertEqual(scores['channels']['exact']['unique_known'], 0)

    def test_no_guessed_aliases_or_senses(self):
        self.add((0, 'another-family', 'confirmed'), (2, 'f', 'confirmed'))
        observations, _, review, _, _ = self.evaluate()
        self.assertEqual(observations[0]['prediction'], 'not_emitted')
        self.assertEqual(len(review), 1)
        self.assertEqual(summarize(observations, True)['membership']['known_inclusion']['F1'], 0)

    def test_empty_and_overexpansion(self):
        rows, *_ = self.evaluate()
        self.assertEqual(summarize(rows, True)['membership']['known_inclusion']['F1'], 0)
        self.assertIsNone(summarize([], True)['membership']['known_inclusion']['F1'])
        self.add(*[(i, 'f', 'confirmed') for i in range(5)])
        rows, *_ = self.evaluate()
        self.assertEqual(summarize(rows, True)['membership']['known_inclusion']['precision'], .5)

    def test_technical_failure_on_positive_is_fn(self):
        self.data['queries'] = [{'id': 'q', 'status': 'technical_failure', 'candidates': []}]
        rows, *_ = self.evaluate()
        stats = summarize(rows, True)['membership']
        self.assertEqual(stats['known_inclusion']['FN'], 2)
        self.assertEqual(stats['explicit_reject_TN'], 0)

    def test_closed_and_omitted_work_refused(self):
        with self.assertRaises(ValueError):
            validate(self.data, self.queries, 'independent_test')
        self.data['queries'] = []
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_alias_and_alternative(self):
        self.add((0, 'recorded-alias', 'confirmed'))
        row = self.data['scoped_predictions'][0]
        index = scope_index([row, row], {'family_id': {'recorded-alias': 'f'}})
        self.assertEqual(len(index['f', 'en', 'l0', 's0']['paths']), 2)
        self.assertTrue(ref.alternative_analysis(['-t'], [{'id': 'a', 'atoms': ['-t']}])['exact'])
        self.assertIsNone(ref.alternative_analysis(['-x'], [{'id': 'a', 'atoms': ['-t']}])['exact'])

    def test_stopping_duplicate_models_and_ties(self):
        trace = {'calculation_sample': [{'language': 'en', 'model_id': 'm', 'membership_id': key} for key in ['a','b']],
                 'stop_proofs': [{'claimed': True, 'evidence': {'remaining_complete': True,
                 'remaining_upper_F': [15], 'retained_lower_P': [15, 20, 25, 30, 35]}}],
                 'approximate_matches': [{'query': 'ab', 'candidate': 'ax'}],
                 'representative_controls': [{'chosen': 'b', 'complete': True, 'members': [
                    {'id': key, 'F': [25, 25], 'membership': 'confirmed'} for key in ['a','b']]}]}
        outcomes = {mark['check']: mark['status'] for mark in check_trace(trace)}
        self.assertEqual(outcomes['unique_models'], 'failed')
        self.assertEqual(outcomes['search_stopping'], 'failed')
        self.assertEqual(outcomes['approximate_search'], 'failed')
        self.assertEqual(outcomes['representative_choice'], 'pass')

    def test_atomic_immutable_and_checkpoint_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            location = Path(tmp) / 'result.json'
            atomic(location, canonical({'data': [], 'data_sha256': 'wrong'}))
            atomic(location, location.read_bytes())
            with self.assertRaises(ValueError):
                atomic(location, b'new data')
            with self.assertRaises(ValueError):
                checkpoint(location)

    def test_comparison_refuses_unpaired_inputs(self):
        self.assertFalse(compare({'mode': 'development'}, {'mode': 'internal_validation'})['comparable'])

    def test_partial_bounds_and_statistics(self):
        estimate = ref.finite_bounds(80, 5, 20, 50, 15, 10)
        self.assertEqual(estimate['precision']['lower'], .8)
        self.assertEqual(estimate['precision']['upper'], .95)
        self.assertAlmostEqual(ref.exact_sign_test([1, 1, 1, 1, 1])['p_two_sided'], .0625)


if __name__ == '__main__':
    unittest.main()
