"""Regression controls on exact-literal and subset frequencies; no real corpus inference."""
from copy import deepcopy
import unittest
from apply_dlex_typed_subset import parse_ipm

class TestTypeIPM(unittest.TestCase):
    def setUp(self):
        self.packet = dict(word="form",raw_lemma_line=[10,"form",82,"0.6703564776012001"],
            raw_typed_rows=[[100,"Forme","form","adja",81,82,"a"*64],[200,"form","form","adjd",1,82,"b"*64]],
            source_IPM=[0.670356,0.670356])
    def test_exact(self):
        self.assertEqual(parse_ipm(self.packet),(0.670356,0.670356))
    def test_one_token_is_other_pos(self):
        self.packet["raw_typed_rows"][1][3]="vvpp"
        self.packet["source_IPM"][0]=0.662181
        self.assertEqual(parse_ipm(self.packet),(0.662181,0.670356))
    def test_incomplete_aggregate_rejected(self):
        self.packet["raw_typed_rows"].pop()
        with self.assertRaises(ValueError):
            parse_ipm(self.packet)
    def test_case_distinguished(self):
        self.packet["raw_typed_rows"][0][2]="Form"
        with self.assertRaises(ValueError):
            parse_ipm(self.packet)
    def test_duplicate(self):
        self.packet["raw_typed_rows"].insert(0,deepcopy(self.packet["raw_typed_rows"][0]))
        with self.assertRaises(ValueError):
            parse_ipm(self.packet)

if __name__=="__main__":
    unittest.main()
