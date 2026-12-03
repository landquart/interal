import unittest
from plan_stage643_shared_formation_graph import plan

def row(scope, slots=1, lang="la", head="scriptum"):
    return dict(scope=scope,word="test",archival_POS="noun",
        exact_literal_slots=[["pin",1,"hash",i] for i in range(slots)],
        explicit_donor_lookup_hints=[[lang,head],[lang,head]], next_source_check="assessment")

def group(name,*rows, language="en", mixed=False):
    return dict(archival_group=name,hypotheses_only=True,language=language,family="test",
                contains_uninspected_non_development_scope=mixed,pending_development_readings=rows)

class SharedFormationGraphTests(unittest.TestCase):
    def test_share_only_retrieval_not_recipient_or_decision(self):
        rows, counts=plan([group("en",row("a")),group("de",row("b"),language="de")])
        self.assertEqual(len(rows),1)
        self.assertEqual(len(rows[0]["eligible_recipients"]),2)
        self.assertEqual(rows[0]["conditional_whole_groups"],["de","en"])
        self.assertEqual(counts["avoided_duplicate_requests_if_run_all_edges"],1)
        self.assertEqual(counts["automatic_membership_or_model_decisions"],0)

    def test_partial_group_does_not_count_and_unsettled_scopes_kept(self):
        rows, counts=plan([group("part",row("a"),row("b",slots=2)),
                          group("mixed",row("c"),mixed=True),group("unknown",row("d",slots=0))])
        self.assertEqual(rows[0]["conditional_whole_groups"],[])
        self.assertEqual(counts["development_scopes_not_routed_by_this_strategy"],3)
        self.assertEqual(counts["archive_development_scopes_seen"],4)

    def test_historical_languages_and_alternatives_not_merged(self):
        rows, counts=plan([group("en",row("a",lang="la")),group("fr",row("b",lang="fro"))])
        self.assertEqual(len(rows),2)
        self.assertEqual(counts["avoided_duplicate_requests_if_run_all_edges"],0)

    def test_duplicate_scope_fails_closed(self):
        with self.assertRaises(ValueError):
            plan([group("one",row("a")),group("two",row("a"))])
