import unittest
from verify_stage643_auditio_expanded_finite_frontier import CUE,fold,upper_from_hits,f_upper,target_spell

class AuditioExpandedTests(unittest.TestCase):
    def test_prefixed_not_just_stem_start(self):
        self.assertTrue(target_spell('it','radioaudizione'))
        self.assertTrue(target_spell('es','preaudición'))
        self.assertFalse(target_spell('it','auditore'))
        self.assertFalse(target_spell('es','auditoría'))

    def test_literal_normalization(self):
        self.assertTrue(CUE.search(fold('Dal latino audītiōnem.')))
        self.assertFalse(CUE.search(fold('uomo uditivo.')))

    def test_frequency_no_missing_unknown_or_folded_alias_transfers(self):
        self.assertIsNone(upper_from_hits('audición',[['1','audicion',90]],{'coverage':'full'}))
        self.assertIsNone(upper_from_hits('audición',[],{'coverage':'unknown'}))
        self.assertIsNone(upper_from_hits('audición',[],{'coverage':'truncated'}))
        self.assertEqual(upper_from_hits('audición',[],{'coverage':'full'}),0)

    def test_unknown_remains_conservatively_unbounded(self):
        self.assertEqual(f_upper({'book':None}, {'book':{'category':'normative'}}),100)
        self.assertEqual(f_upper({'book':0,'web':None},
            {'book':{'category':'normative'},'web':{'category':'web'}}),50)

if __name__=='__main__':unittest.main()
