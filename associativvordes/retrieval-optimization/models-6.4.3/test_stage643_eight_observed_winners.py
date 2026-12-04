import unittest
from verify_stage643_eight_observed_winners import proof_archive,proof_outside,strictly_below

class RivalTests(unittest.TestCase):
    def test_strictly_less_not_equal_or_zero_incumbent(self):
        self.assertTrue(strictly_below(4.99,5))
        self.assertFalse(strictly_below(5,5))
        self.assertFalse(strictly_below(0,0))
    def test_outside_bound_not_replaced_by_lower(self):
        r=dict(documented_separate_model=None,every_observed_reading_is_excluded_from_this_model_only=False,
            every_observed_reading_is_grammatical_or_owner_excluded=False,exact_source_consolidated_F=[1,5],highest_observed_ceiling=9)
        with self.assertRaises(ValueError):proof_outside("model",r,5)
        self.assertEqual(proof_outside("model",r,6)["upper_F"],5)
    def test_exact_other_branch_allowed_but_same_branch_not_enough(self):
        q=dict(documented_model="model B",authority="exact_confirmed_archive_scope")
        args=("model A","m",q,"unknown",{},{},{},{},5,set())
        self.assertEqual(proof_archive(*args)["method"],"exact_other_first_model")
        q["documented_model"]="model A"
        with self.assertRaises(ValueError):proof_archive(*args)
    def test_archival_ceiling_keeps_original_provenance(self):
        r=proof_archive("model","m",None,"unknown",{"m":[1,6]},{"m":5},{"m":4},{},5,set())
        self.assertEqual(r["upper_F"],4)
        self.assertEqual(r["upper_sources"],dict(lexical_interval=6,verified_project_cap=5,frozen_development_spelling=4))
    def test_inherited_floor_may_not_decrease(self):
        args=("model","m",None,"ceiling_strictly_below_verified_frequency_floor",{},{},{},{"verified_positive_F_floor":5})
        with self.assertRaises(ValueError):proof_archive(*args,4,set())
        self.assertEqual(proof_archive(*args,5,set())["method"],"pinned_strict_bound_inherited")
