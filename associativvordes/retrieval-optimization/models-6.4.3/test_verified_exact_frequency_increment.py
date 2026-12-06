"""Pin exact French source points, model parity, and combined resume contract."""
import gzip
import hashlib
import json
from pathlib import Path
import unittest

PACK=Path(__file__).parent/'closeout-replay-20261206'


class ExactFrequencyIncrement(unittest.TestCase):
    def test_exact_french_points_and_admitted_winners(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (baseline, (_, ((digest,name),))), = FREQUENCY_WAVES.items()
        raw=(PACK/name).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        rows=list(map(json.loads,gzip.decompress(raw).splitlines()))
        self.assertEqual(len(rows),8)
        self.assertEqual({r['word'] for r in rows},{'habituel','intact','ferrugineux','excroissance'})
        self.assertTrue(all(not r['sense_IPM_certified'] and r['IPM'][0]==r['IPM'][1] for r in rows))
        receipt=json.loads((PACK/'exact-fr-four-frequency-dual-replay.json').read_text())
        previous=json.loads((PACK/'exact-fondeo-dual-replay.json').read_text())
        self.assertEqual(baseline,previous['replay_sha256']['index.sqlite'])
        self.assertEqual(receipt['evidence_packet_sha256'],digest)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['output_sha256']['remaining.jsonl.gz'],previous['replay_sha256']['remaining.jsonl.gz'])
        self.assertEqual(receipt['rank_before']['admitted_finite_winners'],995)
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'],999)
        self.assertEqual(receipt['rank_after']['globally_certified'],0)

    def test_mixed_cycle_reuses_verified_morphology_and_frequency(self):
        r=json.loads((PACK/'reviewed-mixed-cycle-validation.json').read_text())
        f=json.loads((PACK/'exact-fr-four-frequency-dual-replay.json').read_text())
        self.assertEqual(r['checkpoint_sha256'],f['output_sha256']['index.sqlite'])
        self.assertEqual(r['replayed_from_cache'],['sensorial','fondeo','fr-four-source-lexical'])
        self.assertFalse(r['second_run_new_builds'] or r['stage_completed'])
