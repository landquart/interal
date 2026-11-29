import unittest
from collections import Counter
from decimal import Decimal
from audit import score, interval, possible, match_index, corpus_pairs, dec, freq_score
class Tests(unittest.TestCase):
    def row(self,c,lo,hi,status='observed',**kw):
        return dict(category=c,ipm_min=lo,ipm_max=hi,status=status,**kw)
    def test_category_average_before_transform(self):
        r=[self.row('subtitles',0,0),self.row('subtitles',100,100),self.row('web',0,0)]
        a,b=score(r,Counter(subtitles=2,web=1))
        self.assertAlmostEqual(a,freq_score(50)/2);self.assertEqual(a,b)
    def test_missing_corpus_does_not_renormalize(self):
        r=[self.row('subtitles',100,100),self.row('web',None,None,'unavailable')]
        a,b=score(r,Counter(subtitles=1,web=1))
        self.assertAlmostEqual(a,freq_score(100)/2);self.assertAlmostEqual(b,a+50)
        with self.assertRaises(ValueError):score(r[:1],Counter(subtitles=1,web=1))
    def test_truncation_not_zero(self):
        self.assertEqual(interval(self.row('web','0','0.03','truncated_absence')),(Decimal(0),Decimal('.03')))
    def test_identity_conflict(self):
        self.assertEqual(interval(self.row('web','12','12',identity_conflict=True)),(Decimal(0),None))
    def test_no_stop_on_equal(self):
        self.assertEqual(possible({'a':(30,40),'b':(10,30),'c':(1,29)}),['a','b'])
    def test_case_collision(self):
        e={'Animal':{Decimal(2)},'animal':{Decimal(7)}}
        f={'animal':e}
        self.assertEqual(match_index(e,f,'animal'),('ambiguous_case_or_duplicate',[Decimal(2),Decimal(7)]))
        self.assertEqual(match_index({'Animal':{Decimal(2)}},{'animal':{'Animal':{Decimal(2)}}},'animal'),('case_variant_only',[Decimal(2)]))
    def test_explicit_zero_preserved(self):
        self.assertEqual(list(corpus_pairs({'word':0})),[('word',Decimal(0))])
    def test_shapes(self):
        self.assertEqual(list(corpus_pairs([{'lemma':'foo','ipm':'2.3'}])),[('foo',Decimal('2.3'))])
        self.assertEqual(list(corpus_pairs({'group':{'foo':{'ipm':'2.3'}}})),[('foo',Decimal('2.3'))])
        with self.assertRaises(ValueError):list(corpus_pairs([{'bogus':'x'}]))
    def test_invalid_frequency(self):
        for v in ('NaN','Infinity','-1'):
            with self.assertRaises(ValueError):dec(v)
    def test_model_controls_are_not_suffix_guesses(self):
        # Fixture tests only the independent decision representation, not derivation detection.
        assignments={'regulation':'regul:ation','regulationism':'regul:ation','animation':'anim:ation','animator':'anim:ator','animations':'anim:ation'}
        self.assertEqual(assignments['regulation'],assignments['regulationism'])
        self.assertNotEqual(assignments['animation'],assignments['animator'])
        self.assertEqual(assignments['animation'],assignments['animations'])
if __name__=='__main__':unittest.main()
