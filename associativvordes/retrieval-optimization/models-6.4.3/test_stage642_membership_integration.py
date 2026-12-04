import copy, pathlib, tempfile, unittest
from apply_stage642_memberships import packet,validate,apply
P=pathlib.Path(__file__).resolve().parent
class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=packet(P)
    def test_pins_and_exact_identity(self):
        r,e,d,m,q,g,o=self.data; self.assertEqual(len(m),r['experimental_memberships']);self.assertEqual(sum(x['admitted'] for x in g),r['development_queue_applied'])
    def test_loss_fails_closed(self):
        r,e,d,m,q,g,o=self.data
        with self.assertRaises(ValueError):validate(r,e[:-1],d,m,q,g)
    def test_duplicate_fails_closed(self):
        r,e,d,m,q,g,o=self.data
        with self.assertRaises(ValueError):validate(r,e,d,m+[m[0]],q,g)
    def test_frequency_or_model_promotion_fails(self):
        r,e,d,m,q,g,o=self.data; mm=copy.deepcopy(m);mm[0]['frequency_state']='certified'
        with self.assertRaises(ValueError):validate(r,e,d,mm,q,g)
    def test_identity_drift_fails(self):
        r,e,d,m,q,g,o=self.data;mm=copy.deepcopy(m);x=next(x for x in mm if x['id'].startswith('s642:'));x['sense_id']='wrong'
        with self.assertRaises(ValueError):validate(r,e,d,mm,q,g)
    def test_queue_loss_fails(self):
        r,e,d,m,q,g,o=self.data
        with self.assertRaises(ValueError):validate(r,e,d,m,q[:-1],g)
    def test_wrong_base_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as td:
            a=pathlib.Path(td)/'a';a.write_bytes(b'wrong');b=pathlib.Path(td)/'b'
            with self.assertRaises(ValueError):apply(a,b,P)
            self.assertFalse(b.exists())
    def test_no_protected_promotion(self):
        r,e,d,m,q,g,o=self.data;self.assertFalse(r['protected_labels_accessed']);self.assertEqual(r['protected_scopes']+r['development_queue_scopes'],r['target_queue_scopes']);self.assertTrue(all(x['canonical_id'] is None for x in m))
if __name__=='__main__':unittest.main()
