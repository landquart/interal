"""Small adversarial controls for the finite-sample ranking replay."""
import gzip,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import run_stage643_development_scale_rank_replay as runner

L='en'
F='et11:family:demo'
G='et11:model:demo'
M='stage643:model:demo'
I='et11:membership:1'
J='et11:membership:2'
K='et11:membership:3'
S='derivative_working_only'

def frame(*ids):return [(i,F,L,G,S) for i in ids]
def run(ids,bindings=None,caps=None):
    return runner.comparison(frame(*ids),{I:M,**(bindings or {})},[(M,F,L,I,'et11:lexeme:1',(20,30))],caps or {})

class ScaleRankReplay(unittest.TestCase):
    def test_strictly_lower_cap_allows_only_local_dominance(self):
        result,details=run((I,J),caps={J:19.9})
        self.assertEqual(details[M],('positive_floor_beats_all_in_sample_rivals',0))
        self.assertEqual(result['comparison_counts']['withheld_by_incomplete_inventory_gate'],1)

    def test_tied_upper_cap_stays_a_live_rival(self):
        _,details=run((I,J),caps={J:20})
        self.assertEqual(details[M],('at_least_one_in_sample_rival_not_ruled_out',1))

    def test_unknown_cap_defaults_to_one_hundred(self):
        result,details=run((I,J))
        self.assertEqual(details[M][1],1)
        self.assertEqual(result['comparison_counts']['potential_rivals_with_uncapped_default_100'],1)

    def test_only_explicit_binding_removes_different_model(self):
        result,details=run((I,J,K),bindings={J:M+':other',K:M},caps={J:100,K:100})
        self.assertEqual(details[M][1],1)
        self.assertEqual(result['comparison_counts']['explicit_other_model_not_competing'],1)

    def test_unsampled_incumbent_is_not_examined(self):
        result,details=run((J,))
        self.assertEqual(details,{})
        self.assertEqual(result['incumbents_not_in_sample'],1)

    def test_positive_floor_is_enforced_at_registry_boundary(self):
        q=dict(model=M,family=F,language=L,global_representative_certified=False,
               working_representative=dict(scope=I,lexeme='et11:lexeme:1',F=[0,5]))
        raw=(json.dumps(q)+'\n').encode()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'r.gz';p.write_bytes(gzip.compress(raw,mtime=0))
            with patch.object(runner,'REGISTRY',runner.digest(raw)):
                with self.assertRaisesRegex(ValueError,'positive lower bound'):
                    runner.registry(p,frame(I))

    def test_unpinned_registry_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'r.gz';p.write_bytes(gzip.compress(b''))
            with self.assertRaisesRegex(ValueError,'snapshot drift'):
                runner.registry(p,frame(I))
