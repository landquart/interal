import unittest
from migrate import union_counts,ipm
class AllocationTests(unittest.TestCase):
    def test_ambiguity_and_alias_union(self):
        g=[(['walk'],20),(['walk','walker'],30),(['walker','walked'],10),(['other'],15)]
        z=union_counts(g,{'a':{'walk','walker'},'b':{'walk'},'c':{'absent'}},100,25,4)
        self.assertEqual(z['a'],(50,60,85))
        self.assertEqual(z['b'],(20,50,75))
        self.assertEqual(z['c'],(0,0,25))
    def test_no_first_read_allocation(self):
        z=union_counts([(['x','y'],100)],{'x':{'x'},'y':{'y'}},100,0,1)
        self.assertEqual(z,{'x':(0,100,100),'y':(0,100,100)})
    def test_no_false_absence(self):
        z=union_counts([(['other'],90)],{'x':{'x'}},100,10,1)
        self.assertEqual(z['x'],(0,0,10))
        self.assertEqual(ipm(z['x'][2],100),100000.)
    def test_mass_conservation(self):
        with self.assertRaises(ValueError):union_counts([(['a'],90)],{'a':{'a'}},100,0,1)
    def test_duplicate_reading(self):
        with self.assertRaises(ValueError):union_counts([(['a','a'],100)],{'a':{'a'}},100,0,1)
if __name__=='__main__':unittest.main()
