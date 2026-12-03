"""Parity of the optimized provenance join, including non-ASCII folded keys."""
import sqlite3
import unittest

from saved_documentary_route_lookup import collect_saved_routes, norm


class RouteLookupProof(unittest.TestCase):
    def setUp(self):
        self.base, self.overlay = sqlite3.connect(":memory:"), sqlite3.connect(":memory:")
        self.addCleanup(self.base.close)
        self.addCleanup(self.overlay.close)
        self.base.execute("CREATE TABLE archival_diagnostic(family,language,word)")
        self.base.execute("CREATE TABLE proposal(query,language,word,PRIMARY KEY(query,language,word))")
        self.overlay.execute("CREATE TABLE added_search_pair(query,language,word,PRIMARY KEY(query,language,word))")

    def test_scoped_lookup_preserves_channels_accent_and_original_casefold(self):
        fam = "et11:family:one"
        self.base.execute("INSERT INTO archival_diagnostic VALUES (?,?,?)", (fam, "de", "Straße"))
        self.base.executemany("INSERT INTO proposal VALUES (?,?,?)", [
            ("et11:element:one","de","STRASSE"), (fam,"fr","École"), (fam,"fr","ecole"),
            ("et11:element:two","de","STRASSE"), ("other:family:one","de","Straße"),
            ("et11:element:one","en","Straße"), ("et11:element:one","de","Stra-ße"),
        ])
        self.overlay.executemany("INSERT INTO added_search_pair VALUES (?,?,?)", [
            ("et11:element:one","fr","ÉCOLE"), (fam,"de","straße")
        ])
        wanted = {(fam,"de",norm("Straße")), (fam,"fr",norm("École")), (fam,"fr",norm("Écoles"))}
        for global_tag in (False,True):
            got = collect_saved_routes(self.base,self.overlay,wanted,global_tag=global_tag,serial=False)
            exact = collect_saved_routes(self.base,self.overlay,wanted,global_tag=global_tag,serial=True)
            self.assertEqual(got,exact)
            self.assertEqual(got[fam,"de","strasse"],{"archive","previous_proposal","new_proposal"})
            self.assertEqual(got[fam,"fr","école"],{"previous_proposal","new_proposal"})
            self.assertNotIn((fam,"fr","ecoles"),got)

    def test_odd_future_namespace_uses_exact_fallback(self):
        family="vendor:family:legacy"
        self.base.execute("INSERT INTO proposal VALUES (?,?,?)",("vendor:element:legacy","fr","nœud"))
        keys={(family,"fr","nœud")}
        self.assertEqual(collect_saved_routes(self.base,self.overlay,keys,global_tag=True,serial=False)[family,"fr","nœud"],
                         {"previous_proposal"})
        self.assertNotIn((family,"fr","nœud"), collect_saved_routes(self.base,self.overlay,keys,global_tag=False,serial=False))
