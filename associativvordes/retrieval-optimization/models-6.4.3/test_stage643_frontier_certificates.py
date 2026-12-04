"""Regression controls against promoting unfinished experimental rankings."""
from copy import deepcopy
from unittest import TestCase
from verify_stage643_frontier_certificates import audit, outside_secondary_review, keyed

def external(upper):
    return dict(documented_separate_model=None,every_observed_reading_is_excluded_from_this_model_only=False,
        every_observed_reading_is_grammatical_or_owner_excluded=False,exact_source_consolidated_F=None,
        highest_observed_ceiling=upper)

class FrontierGuardTests(TestCase):
    def ext(self, rows, untriaged=()):
        return dict(observed_outside_candidates=rows,untriaged_potentially_competitive_outside_spellings=untriaged)

    def test_strict_outside_gate_keeps_ties_and_untriaged_live(self):
        self.assertEqual(outside_secondary_review(self.ext([external(5)]),"model",6),
                         {"strictly_lower_upper_bound":1})
        with self.assertRaisesRegex(ValueError,"open or tied"):
            outside_secondary_review(self.ext([external(6)]),"model",6)
        with self.assertRaisesRegex(ValueError,"untriaged"):
            outside_secondary_review(self.ext([external(5)],["unresolved"]),"model",6)

    def test_exact_outside_model_diff_can_discharge_but_not_same_model(self):
        e=external(80)
        e["documented_separate_model"]="some-model"
        self.assertEqual(outside_secondary_review(self.ext([e]),"model",6),{"exact_other_model":1})
        with self.assertRaisesRegex(ValueError,"open or tied"):
            outside_secondary_review(self.ext([e]),"some-model",6)

    def test_duplicate_identity_refuses_to_scrub_competitors(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            keyed([dict(scope="a"),dict(scope="a")],"scope")

    def test_local_record_cannot_be_promoted_or_lose_incumbent_identity(self):
        m=dict(model="m",language="de",family="fa",working_representative=dict(F=[1,10],scope="s"),global_representative_certified=False)
        frontier=dict(model="m",language="de",family="fa",global_inventory_certified=False,final_representative=None,
                      incumbent=deepcopy(m["working_representative"]))
        m["current_observed_frontier"]=frontier
        broken=deepcopy(m)
        broken["current_observed_frontier"]["final_representative"]="scope"
        with self.assertRaisesRegex(ValueError,"promoted globally"):
            audit([broken],{},[],[])
        frontier["incumbent"]["F"][0]=2
        with self.assertRaisesRegex(ValueError,"stale incumbent"):
            audit([m],{},[],[])
