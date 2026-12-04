"""Frame and privacy guard unit tests for the development-only pilot."""
import sqlite3, unittest
from run_stage643_development_scale_pilot import auth, nested, join

F='et11:family:ag'; G='et11:model:fixture'
def fixture(n,lang='en',status='derivative_working_only'):
    return (f'et11:membership:{n}',F,lang,G,status)

class PilotTests(unittest.TestCase):
    def test_stratified_prefix_is_nested_and_bounded(self):
        rows=[fixture(n, ('en','fr')[n%2]) for n in range(1000)]
        a=[(level,{r[0] for r in frame}) for level,frame in nested(rows)]
        self.assertEqual([(p,len(ids)) for p,ids in a], [(1,10),(5,50),(25,250),(100,1000)])
        self.assertTrue(all(x<y for (_,x),(_,y) in zip(a,a[1:])))
        self.assertEqual(a[-1][1],{r[0] for r in rows})
    def test_bad_namespace_repeat_and_status_are_rejected(self):
        for rows in ([fixture(1),fixture(1)], [fixture(1,status='owner_scope_excluded_or_transferred')],
                     [("unknown",*fixture(1)[1:])]):
            with self.assertRaisesRegex(ValueError,'identity/uniqueness'):
                list(nested(rows))
    def test_authorizer_denies_content_and_outside_tables(self):
        db=sqlite3.connect(':memory:')
        db.executescript('create table archival_diagnostic(id text,split text,payload text);create table outside(id text);')
        db.set_authorizer(auth)
        self.assertEqual(db.execute("select id from archival_diagnostic where split='development'").fetchall(),[])
        for q in ('select payload from archival_diagnostic','select id from outside','delete from archival_diagnostic'):
            with self.assertRaises(sqlite3.DatabaseError):db.execute(q)
    def test_missing_bucket_does_not_remove_scope_and_model_join_is_exact(self):
        rows=[fixture(1),fixture(2)]
        one=join(rows,{}, {rows[0][0]:'model-A'})
        self.assertEqual(one['scopes_by_bucket_first_blocker'],{'no_archive_bucket_exact_join':2})
        self.assertEqual(one['exact_documented_model_scopes'],1)
        self.assertEqual(one['exact_bound_models'],1)
    def test_archive_family_or_language_drift_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'crosses family or language'):
            join([fixture(1)],{G:(F,'fr','first')},{})
