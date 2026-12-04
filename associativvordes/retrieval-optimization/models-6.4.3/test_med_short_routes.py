import unittest
from audit_stage643_med_short_routes import key,matches

class EditorialLocatorTests(unittest.TestCase):
    def test_exact_head_variant_flags_and_homographs_remain_separate(self):
        data=b"""<HEADWORDS>
        <ENTRY ID="MED1"><FORM><HDORTH><REG>test</REG><ORIG>t&#x0113;st</ORIG></HDORTH>
        <POS><PS EXPAN="noun">n.</PS></POS><ORTH><REG>teste</REG></ORTH></FORM></ENTRY>
        <ENTRY ID="MED2" DUB="y"><FORM><HDORTH><REG>test</REG></HDORTH><POS><PS EXPAN="verb">v.</PS></POS></FORM></ENTRY>
        <ENTRY ID="MED3" DEL="y"><FORM><HDORTH><REG>testen</REG></HDORTH><ORTH><REG>test</REG></ORTH></FORM></ENTRY>
        </HEADWORDS>"""
        got,n,_=matches(data,{"test","teste","missing"})
        self.assertEqual(n,3)
        self.assertEqual([(r["entry"],r["exact_kind"],r["flags"]) for r in got["test"]],
                         [("MED1","head",[]),("MED2","head",["DUB"]),("MED3","variant",["DEL"])])
        self.assertEqual([r["entry"] for r in got["teste"]],["MED1"])
        self.assertEqual(got["missing"],[])
    def test_not_fuzzy(self):
        self.assertEqual(key(" ŌNE "),"ōne")
        self.assertNotEqual(key("ōne"),key("one"))
        self.assertNotEqual(key("wort-h"),key("worth"))
