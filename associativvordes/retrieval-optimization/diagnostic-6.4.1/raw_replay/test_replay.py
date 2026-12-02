import gzip
import json
from pathlib import Path
import tempfile
import types
import unittest

from .replay import database, hk, iter_routes, sha, source_scan
from .overlay import append_candidates, load_overlay

class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.parser=types.SimpleNamespace(tree_groups=lambda _t: [],article_text=lambda a:a.get("etymology_text",""))
        self.seed={"query":"q","state":"exact_source_head"}
        self.anchors={("la","agere"):[self.seed]}

    def article(self, donor="agere", relation="bor"):
        return {"lang_code":"en","word":"test","pos":"verb",
            "etymology_templates":[{"name":relation,"args":{"1":"en","2":"la","3":donor}}]}

    def test_exact_anchor(self):
        self.assertEqual(hk("la-vul","Āgere"),("la","agere"))
        self.assertEqual([x[1] for x in iter_routes(self.article(),self.parser,self.anchors)],["typed_ancestry"])
        self.assertEqual(list(iter_routes(self.article("extraagere"),self.parser,self.anchors)),[])
        self.assertEqual(list(iter_routes(self.article("-agere"),self.parser,self.anchors)),[])

    def test_compound_stays_separate(self):
        a=self.article()
        a["etymology_templates"]=[{"name":"compound","args":{"1":"en","2":"la:agere","3":"other"}}]
        self.assertEqual([x[1] for x in iter_routes(a,self.parser,self.anchors)],["typed_component"])

    def test_checkpoints_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/"one.gz"
            with gzip.open(a,"wb") as file:
                file.write(json.dumps(self.article()).encode()+b"\n")
            db=database(root/"x.sqlite")
            with self.assertRaises(ValueError):
                source_scan(db,"de",a,(sha(a),2),self.anchors,self.parser,set(),set())
            self.assertEqual(db.execute("SELECT COUNT(*) FROM route").fetchone()[0],0)
            for _ in range(2):
                source_scan(db,"de",a,(sha(a),1),self.anchors,self.parser,set(),set())
            self.assertEqual(db.execute("SELECT COUNT(*) FROM route").fetchone()[0],1)
            with self.assertRaises(ValueError):
                source_scan(db,"de",a,("0"*64,1),self.anchors,self.parser,set(),set())
            db.close()

    def test_overlay_cannot_change_existing_authority(self):
        existing={"scope_resolution":{"status":"owner_excluded"}}
        self.assertIs(append_candidates(existing,None,"q","en","test"),existing)
        out=append_candidates(existing,{("q","en","test"):[1]},"q","en","test")
        self.assertEqual(out["scope_resolution"],existing["scope_resolution"])
        self.assertEqual(out["raw_source_spelling_candidates"],[1])
        self.assertNotIn("raw_source_spelling_candidates",existing)

    def test_bad_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"receipt.json").write_text("{}")
            with self.assertRaises(ValueError):
                load_overlay(root)

if __name__=="__main__":
    unittest.main()
