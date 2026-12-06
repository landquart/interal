"""Tests for exact current documentary work routing, not adjudication."""
import copy
import importlib.util
from pathlib import Path
import unittest

PACK = Path(__file__).parent/'closeout-replay-20261206'/'source-search-planning'
spec = importlib.util.spec_from_file_location('next_documentary', PACK/'prioritize_next_documentary_evidence.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DocumentaryPriority(unittest.TestCase):
    def setUp(self):
        self.plan = module.read(PACK/'no-rework-campaigns-after-sensorial.json.gz')
        self.spec = module.read(PACK/'exact-documentary-next-evidence-register.json')

    def test_partitions_current_99_scopes_without_exclusions(self):
        result = module.execute(self.plan, PACK, self.spec)
        covered = {s for r in result['next_evidence_routes'] for s in r['scopes']}
        remaining = set(result['priority_scope_ids_without_pinned_targeted_route'])
        self.assertEqual(len(covered), 20)
        self.assertFalse(covered & remaining)
        self.assertEqual(covered | remaining, {r['scope'] for r in self.plan['active']})
        self.assertTrue(result['research_reuse_only_no_competition_or_membership_changes'])
        self.assertFalse(result['stage_completed'])

    def test_changed_proof_or_lexical_identity_fails_closed(self):
        source = copy.deepcopy(self.spec)
        s = source['routes'][0]['sources']
        k = next(iter(s))
        s[k] = '0'*64
        with self.assertRaisesRegex(ValueError, 'packet changed'):
            module.execute(self.plan, PACK, source)
        source = copy.deepcopy(self.spec)
        source['routes'][0]['identities'][0]['sense'] += '_wrong'
        with self.assertRaisesRegex(ValueError, 'identity changed'):
            module.execute(self.plan, PACK, source)
