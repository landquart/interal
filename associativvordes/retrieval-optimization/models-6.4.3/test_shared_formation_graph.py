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

class TerminalLinksTests(unittest.TestCase):
    def entry(self, ident, head, body):
        return f'<entryFree id="{ident}"><orth lang="la" extent="full">{head}</orth>{body}</entryFree>'.encode()

    def lead(self):
        return {"historical_lookup":{"language":"la","heading":"instans"},
                "eligible_recipients":[{"scope":"development"}],"conditional_whole_groups":["open"]}

    def test_explicit_bidirectional_location_only(self):
        from scout_stage643_classical_terminal_links import links
        child=self.entry("a","instans",'v. insto <hi rend="ital">fin.</hi>')
        parent=self.entry("b","in-sto",'<orth lang="la" extent="full">instans</orth>')
        entries,n=links(child+parent,[self.lead()])
        self.assertEqual(n,1)
        self.assertEqual(len(entries),1)
        self.assertEqual(entries[0]["recipient_scopes"],["development"])
        self.assertTrue(entries[0]["historical_role_only_requires_recipient_validation"])

    def test_later_comparison_or_competing_parent_does_not_count(self):
        from scout_stage643_classical_terminal_links import links
        child=self.entry("a","instans",'v. insto <hi rend="ital">fin.</hi>')
        parent=self.entry("b","in-sto",'<orth lang="la" extent="full">instans</orth>')
        self.assertEqual(links(child+parent+self.entry("c","insto",''),[self.lead()])[0],[])
        self.assertEqual(links(child+self.entry("b","in-sto",'simile instans'),[self.lead()])[0],[])

class WholeGroupBundlesTests(unittest.TestCase):
    def test_multiple_lookups_cover_every_exact_scope_without_resolving_any(self):
        from prioritize_stage643_complete_source_bundles import bundle
        g=group("full",row("a",head="alpha"),row("b",head="beta"),language="fr")
        graph,_=plan([g])
        bundles, deferred=bundle(graph,[g])
        self.assertEqual(deferred,0)
        self.assertEqual(len(bundles),1)
        self.assertEqual(len(bundles[0]["ranked_source_lookups"]),2)
        self.assertTrue(bundles[0]["retrieval_hypotheses_not_formations"])

    def test_groups_with_an_unrouted_scope_remain_in_census(self):
        from prioritize_stage643_complete_source_bundles import bundle
        a=group("incomplete",row("a",slots=2),row("b"))
        b=group("mixed",row("c"),mixed=True)
        graph,_=plan([a,b])
        self.assertEqual(bundle(graph,[a,b]),([],2))
