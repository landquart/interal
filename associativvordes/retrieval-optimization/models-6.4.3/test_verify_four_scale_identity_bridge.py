import sqlite3,unittest
from collections import Counter
import verify_four_scale_identity_bridge as v
class GuardTests(unittest.TestCase):
    def test_strict_no_inferred_alias_mapping(self):
        r=v.exact_bridge([('E:1','s44:inter'),('E:2','s11:liber')],{'E:1','E:2','E:3'},
                         Counter({'s11:inter':100,'s11:liber':2}),Counter({'s11:liber':5}))
        self.assertEqual(r['strictly_exact_element_id_modern_overlap'],['s11:liber'])
        self.assertEqual(r['unit_count_without_explicit_alignment'],1)
        self.assertEqual(r['bound_models_incident_to_exact_element_ids'],5)
    def test_aligned_element_collisions_fail(self):
        with self.assertRaises(ValueError):
            v.exact_bridge([('E:1','x'),('E:2','x')],{'E:1','E:2'},Counter(),Counter())
    def test_protected_read_denied(self):
        db=sqlite3.connect(':memory:')
        db.executescript('CREATE TABLE unit(id,form);CREATE TABLE alignment(unit,element_id,payload);CREATE TABLE secret(label);')
        db.set_authorizer(v.auth)
        for q in ['SELECT form FROM unit','SELECT payload FROM alignment','SELECT label FROM secret']:
            with self.assertRaises(sqlite3.DatabaseError):db.execute(q)
        self.assertEqual(db.execute('SELECT unit,element_id FROM alignment').fetchall(),[])
