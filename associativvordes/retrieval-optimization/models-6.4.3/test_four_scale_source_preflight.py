import sqlite3, unittest
from verify_stage643_four_scale_source_preflight import safe_authorizer, ceiling, scope_manifest
class ScalePreflightTests(unittest.TestCase):
    def test_only_scope_metadata_is_visible(self):
        with sqlite3.connect(":memory:") as d:
            d.executescript("""create table unit(id, language, source_role, normative_status, canonical_element_id, form);
              create table held_labels(hidden); insert into unit values ('E:a','en','historical_anchor','not_assessed',NULL,'foo');
              insert into held_labels values ('never read');""")
            d.set_authorizer(safe_authorizer)
            self.assertEqual(d.execute("select id, language from unit").fetchall(),[('E:a','en')])
            for sql in ("select form from unit","select hidden from held_labels","select count(*) from held_labels","update unit set id='changed'"):
                with self.assertRaises(sqlite3.DatabaseError):d.execute(sql).fetchall()
    def test_ceiling_of_strata_can_exceed_unstratified_ceiling(self):
        self.assertEqual(ceiling(219619,1),2197)
        self.assertEqual(ceiling(233933,1),2340)
        self.assertEqual(ceiling(1,1)+ceiling(1,1),2)
        self.assertEqual(ceiling(2,1),1)
    def test_duplicate_identity_rejected_before_sampling(self):
        row=("E:a","en","historical_anchor","not_assessed",None)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            scope_manifest([row,row],{})
    def test_source_unit_is_not_normative_proof(self):
        for status,canonical in (("normative","ID1"),("not_assessed","ID1"),("accepted",None)):
            with self.assertRaisesRegex(ValueError,"normative scope"):
                scope_manifest([("E:a","en","historical_anchor",status,canonical)],{})
if __name__=="__main__": unittest.main()
