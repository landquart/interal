"""Contract checks for the executed, resumable late-packet cycle."""
import json
from pathlib import Path
import tempfile
import unittest

from replay_stage643_reviewed_late_cycle import write_json

PACK=Path(__file__).parent/'closeout-replay-20261206'


class LateReplayCycle(unittest.TestCase):
    def test_following_reviewed_waves_matches_published_and_reuses_all(self):
        d=json.loads((PACK/'reviewed-late-cycle-validation.json').read_text())
        resolved=json.loads((PACK/'exact-fondeo-dual-replay.json').read_text())
        self.assertEqual(d['checkpoint_sha256'],resolved['replay_sha256']['index.sqlite'])
        self.assertEqual(d['clean_build'],['sensorial','fondeo'])
        self.assertEqual(d['replayed_from_cache'],d['clean_build'])
        self.assertEqual(d['second_run_new_builds'],[])
        self.assertTrue(d['independent_existing_checkpoint_equal'])
        self.assertFalse(d['stage_completed'])

    def test_atomic_journal_replace_preserves_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'journal.json'
            write_json(out,{'stage_completed':False,'pending':['next']})
            write_json(out,{'stage_completed':False,'pending':['new']})
            self.assertEqual(json.loads(out.read_text()),{'stage_completed':False,'pending':['new']})
            self.assertEqual(list(out.parent.iterdir()),[out])
