"""Mutation tests for the conservative candidate-frequency router."""
from copy import deepcopy
import unittest
from plan_stage643_shared_frequency_intake import proof_candidates

SOURCE="de/dlexdb.lemma.cleaned_ipm6.json"
OBS=[dict(source=SOURCE,hits=[dict(match="exact",spelling="Signatur",ipm=.25,rank="50")])]
class CandidateIntakeTests(unittest.TestCase):
    def test_exact_frozen_hit_is_a_locator_only(self):
        (source,route,hit),=proof_candidates("Signatur",OBS)
        self.assertEqual(source,SOURCE)
        self.assertIn("case_resolved_original",route)
        self.assertEqual(hit,OBS[0]["hits"][0])

    def test_other_case_is_not_reused(self):
        self.assertEqual(list(proof_candidates("signatur",OBS)),[])

    def test_zero_and_multiple_spellings_are_not_lower_bounds(self):
        obs=deepcopy(OBS);obs[0]["hits"].append(dict(match="exact",spelling="Signatur",ipm=0,rank="51"))
        self.assertEqual(list(proof_candidates("Signatur",obs)),[])
        obs[0]["hits"].pop();obs[0]["hits"][0]["ipm"]=0
        self.assertEqual(list(proof_candidates("Signatur",obs)),[])

if __name__=="__main__":unittest.main()
