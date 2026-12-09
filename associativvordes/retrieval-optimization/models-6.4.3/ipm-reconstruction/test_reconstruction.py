import unittest, math
from decimal import Decimal
from fractions import Fraction
from integrate_corrected_ipm import scores, count_iv, rounding, classify, annotated_native_route

class FrequencyTests(unittest.TestCase):
    def test_unknown_not_zero_or_reweighted(self):
        cfg={"a":{"category":"subtitles"},"b":{"category":"subtitles"},"c":{"category":"normative"}}
        f,c,w=scores(cfg,{"a":[10,10],"b":[0,None],"c":[4,4]})
        self.assertAlmostEqual(c["subtitles"]["mean_IPM"][0],5)
        self.assertIsNone(c["subtitles"]["mean_IPM"][1])
        self.assertAlmostEqual(c["subtitles"]["weight"],0.5)
        self.assertIsNone(w[1])
    def test_category_before_log(self):
        f,c,w=scores({"a":{"category":"web"},"b":{"category":"web"}},{"a":[0,0],"b":[100,100]})
        self.assertAlmostEqual(f[0],100*math.log(51)/math.log(301))
    def test_weighted_ipm_not_F(self):
        f,c,w=scores({"a":{"category":"normative"},"b":{"category":"mixed"}},{"a":[10,10],"b":[30,30]})
        self.assertAlmostEqual(w[0],15)
        self.assertNotAlmostEqual(f[0],w[0])
    def test_rational_bound(self):
        for n,N in [(1,2000000),(3,1000000),(10,7000001)]:
            lo,hi=count_iv(n,N);x=Fraction(n*1000000,N)
            self.assertLessEqual(Fraction(lo),x);self.assertGreaterEqual(Fraction(hi),x)
    def test_published_precision(self):
        lo,hi=rounding("0.500")
        self.assertLessEqual(Decimal(lo),Decimal("0.4995"));self.assertGreaterEqual(Decimal(hi),Decimal("0.5005"))
    def test_surface_never_lifted(self):
        r=classify("en/hermit_test","i","form",[[1,None,"100","surface_count",None]],{"source":{}},[],[],set())
        self.assertEqual(r["IPM"],[0,None]);self.assertEqual(r["state"],"surface_count_requires_same_corpus_context")
    def test_missing_original_not_zero(self):
        self.assertEqual(classify("s","i","word",[],None,[],[],set())["IPM"],[0,None])
    def test_pos_duplicate_not_summed(self):
        row=[1,"N","3.0","publisher_ipm",{}]
        self.assertIsNone(annotated_native_route("es/corpes_test",[row,row],{},{"pos":"noun"}))
    def test_pos_mismatch_not_transferred(self):
        self.assertIsNone(annotated_native_route("es/corpes_test",[[1,"V","9.0","publisher_ipm",{}]],{},{"pos":"noun"}))
    def test_unknown_identity_no_aggregate(self):
        self.assertIsNone(annotated_native_route("es/corpes_test",[[1,"N","9.0","publisher_ipm",{}]],{},None))
    def test_frequency_cap(self):
        f,_,_=scores({"a":{"category":"web"}},{"a":[500,1000]})
        self.assertLessEqual(f[0],100);self.assertEqual(f[1],100)
if __name__=="__main__":unittest.main()
