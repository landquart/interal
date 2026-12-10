import unittest
from fractions import Fraction
from repair import metadata,equivalent,outwards
class ProfileTests(unittest.TestCase):
    def test_category_mean_before_weight(self):
        c={'a':{'category':'subtitles'},'b':{'category':'subtitles'},'c':{'category':'normative'},'d':{'category':'mixed'}}
        m=metadata(c,{'a':[0.,0.],'b':[10.,10.],'c':[20.,20.],'d':[30.,30.]})
        expected=Fraction(3,7)*5+Fraction(3,7)*20+Fraction(1,7)*30
        self.assertLessEqual(Fraction(m['weighted_IPM'][0]),expected)
        self.assertGreaterEqual(Fraction(m['weighted_IPM'][1]),expected)
        self.assertTrue(m['typed_frequency'])
        self.assertEqual(m['source_counts']['subtitles'],2)
    def test_unknown_not_removed(self):
        c={'a':{'category':'subtitles'},'b':{'category':'subtitles'},'c':{'category':'web'}}
        m=metadata(c,{'a':[0.,None],'b':[20.,20.],'c':[0.,0.]})
        self.assertEqual(m['weighted_IPM'],[5.,None])
        self.assertFalse(m['typed_frequency'])
        self.assertFalse(m['source_bounds_complete'])
    def test_finite_interval_is_typed_not_point(self):
        m=metadata({'a':{'category':'web'}},{'a':[0.,10.]})
        self.assertTrue(m['typed_frequency'])
        self.assertEqual(m['weighted_IPM'],[0.,10.])
    def test_rounding(self):
        q=Fraction(1,3)
        self.assertLessEqual(Fraction(outwards(q,False)),q)
        self.assertGreaterEqual(Fraction(outwards(q,True)),q)
    def test_wrong_roster(self):
        with self.assertRaises(ValueError):metadata({'a':{'category':'web'}},{})
if __name__=='__main__':unittest.main()
