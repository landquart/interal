"""Only synthetic packets. Never imported by the builder."""
import unittest
from build import independent_scores, sample, verdict, wilson, hashlib, dump

class Check(unittest.TestCase):
    def setUp(self):
        self.packet={'fixture':True}
        common=dict(reason='fixture',input_sha256=hashlib.sha256(dump(self.packet).encode()).hexdigest(),Pr=55,Sh=0)
        self.a=dict(common,model='qwen3.6-35b-a3b/latest',Di=80)
        self.b=dict(common,model='deepseek-v4.1-flash',Di=10)

    def test_primary_not_mean(self):
        self.assertEqual(independent_scores(self.packet,self.a,self.b),(80,(10,80)))

    def test_duplicate_or_swapped(self):
        for a,b in [(self.b,self.a),(self.a,self.a),(self.b,self.b)]:
            with self.assertRaises(ValueError):independent_scores(self.packet,a,b)

    def test_reject(self):
        for change in [dict(input_sha256=''),dict(Di=None),dict(Pr=True),dict(Sh=101),dict(reason=' ')]:
            with self.assertRaises(ValueError):independent_scores(self.packet,self.a,self.b|change)

    def test_uncertainty(self):
        self.assertEqual(verdict(0,None,3),'unknown')
        self.assertEqual(verdict(0,3,3),'unknown')
        self.assertEqual(verdict(3,None,3),'meets')
        self.assertEqual(verdict(0,0.499,.5),'below')

    def test_intervals(self):
        for k,n in [(1,0),(2,1),(-1,1),(True,1)]:
            with self.assertRaises(ValueError):wilson(k,n)
        for k,out in [(0,'below'),(15,'unknown'),(100,'meets')]:
            self.assertEqual(sample(20,k,100,3),out)

if __name__=='__main__':unittest.main()
