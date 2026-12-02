import sqlite3
import unittest

from anchored_derivatives import base_links, stem_key
from exact_archive import exact_route, existing_archive_paths, POSITIVE
from lookup import FamilyLookup

class ArchiveReplay(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        for schema in ("chain","glemm"):
            self.db.execute(f"ATTACH ':memory:' AS {schema}")
        for t in ("proposal","owner_proposal","chain.delta","glemm.delta"):
            self.db.execute(f"CREATE TABLE {t}(query,language,word)")
        self.row=dict(query="q",family="f",language="it",word="forma",lexeme_id="l",sense_id="s",status=POSITIVE,id="r")

    def test_exact_archive_only_binds_selected_reading(self):
        f=FamilyLookup(self.db,[],[],archived=[self.row],anchored={("q","it","forma"):[1]})
        res=f.lookup("q","f","it","forma")
        self.assertEqual(res["previously_confirmed_archive_options"],[self.row])
        self.assertEqual(res["prior_scope_anchored_candidates"],[1])
        self.assertNotIn("scope_resolution",res)
        self.assertEqual(f.lookup("q","f","it","forma","l","s")["scope_resolution"]["previously_confirmed_archive_route"],self.row)
        for q,fam,word,l,s in (("q","f","forma","l","bad"),("q","f","forma","bad","s"),
                                ("q","f","Forma","l","s"),("q","other","forma","l","s")):
            self.assertIsNone(f.lookup(q,fam,"it",word,l,s)["scope_resolution"]["previously_confirmed_archive_route"])

    def test_current_exclusion_beats_positive_archive_and_candidates(self):
        e={**self.row,"status":"excluded","decision_id":"new"}
        f=FamilyLookup(self.db,[],[],archived=[self.row],decisions=[e],anchored={("q","it","forma"):[1]})
        x=f.lookup("q","f","it","forma","l","s")
        self.assertEqual(x["previously_confirmed_archive_options"],[])
        self.assertEqual(x["scope_resolution"]["status"],"owner_excluded")
        self.assertIsNone(x["scope_resolution"]["previously_confirmed_archive_route"])
        self.assertEqual(x["prior_scope_anchored_candidates"],[1])
        self.assertEqual(existing_archive_paths([e]),[])
        with self.assertRaises(ValueError):exact_route(POSITIVE,[self.row,self.row])

    def test_scope_and_affix_slot_are_not_interchangeable(self):
        suffix={"name":"suffix","args":{"1":"it","2":"testuale","3":"ità"}}
        foreign={"name":"der","args":{"1":"it","2":"la","3":"textus"}}
        clear={"name":"ety","args":{"1":"it","2":":der","3":"it:testuale"}}
        af={"name":"af","args":{"1":"it","2":"testuale","3":"ità"}}
        matches=list(base_links([suffix,foreign,clear,af],"it"))
        self.assertEqual([(x[0],x[1],x[2]) for x in matches],
            [("explicit_affix_base",0,"testuale"),("explicit_same_language_derivation",2,"testuale")])
        self.assertIsNone(stem_key("it","-tuale"))
        self.assertIsNone(stem_key("it","it:testuale"))

if __name__=="__main__":unittest.main()
