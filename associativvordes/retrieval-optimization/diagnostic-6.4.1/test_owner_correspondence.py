import sqlite3
import unittest
from pathlib import Path
from lookup import FamilyLookup
from owner_correspondence import bind_owner_pagn, load_owner_pagn

class OwnerPagnTest(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        for t in ("chain","glemm"):self.db.execute(f"ATTACH ':memory:' AS {t}")
        for t in ("proposal","owner_proposal","chain.delta","glemm.delta"):
            self.db.execute(f"CREATE TABLE {t}(query,language,word)")
        self.own=load_owner_pagn(Path(__file__).parent/"owner-pagn-decisions.json")

    def test_only_exact_ids_receive_correspondence(self):
        f=FamilyLookup(self.db,[],[],owner_correspondences=self.own)
        self.assertEqual(len(self.own),8)
        for k,r in self.own.items():
            q,fam,l,w,x,s=k
            got=f.lookup(*k)
            self.assertEqual(got["scope_resolution"]["owner_correspondence"],r)
            self.assertEqual(got["scope_resolution"]["status"],"unresolved")
            self.assertFalse(got["legacy_spelling_candidate"])
            for other in ((q,fam,l,w,x,s+"-other"),(q,fam,l,w,x+"-other",s),
                          (q,fam,l,w.upper(),x,s),(q,fam,"en",w,x,s),
                          ("et11:element:other","et11:family:other",l,w,x,s)):
                self.assertIsNone(f.lookup(*other)["scope_resolution"]["owner_correspondence"])
            self.assertNotIn("scope_resolution",f.lookup(q,fam,l,w))

    def test_later_exclusion_keeps_precedence(self):
        key,row=next(iter(self.own.items()))
        decision={**row,"status":"excluded","decision_id":"new"}
        f=FamilyLookup(self.db,[],[],decisions=[decision],owner_correspondences=self.own)
        out=f.lookup(*key)["scope_resolution"]
        self.assertEqual(out["status"],"owner_excluded")
        self.assertIsNone(out["owner_correspondence"])

    def test_archive_identity_must_exist(self):
        self.db.execute("CREATE TABLE archival_diagnostic(id,family,language,word,lexeme_id,sense_id,split,payload)")
        with self.assertRaises(ValueError):bind_owner_pagn(self.db,self.own)

if __name__=="__main__":unittest.main()
