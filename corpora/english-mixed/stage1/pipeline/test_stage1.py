"""Small internal test fixtures are NEVER source documents or release material."""
import itertools, unittest, tempfile, pathlib, json, sqlite3
import build
class Tests(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(build.wordcount("don't re-check 1,000.25. We’re here.\n\nNew ¶."),7)
    def test_exact_intact(self):
        e=[('a',7,''),('b',14,''),('c',23,''),('d',3,'')]
        for goal in range(54):
            opt=max(sum(x[1] for x in sel) for n in range(5) for sel in itertools.combinations(e,n) if sum(x[1] for x in sel)<=goal)
            got=build.tail_subset(e,goal);self.assertEqual(opt,sum(x[1] for x in got));self.assertEqual(len(got),len(set(x[0] for x in got)))
    def test_subset_crosses_checkpoints(self):
        e=[(str(i),37+(i*29)%223,'') for i in range(200)]
        got=build.tail_subset(e,9000);self.assertEqual(sum(r[1] for r in got),9000)
    def test_limits(self):
        rows=[(str(i),50,'example.org',json.dumps([str(i//3)]),str(i)) for i in range(80)]
        got,x=build.balanced(rows,'blog',2000);self.assertLessEqual(sum(r[1] for r in got),900);self.assertGreater(x['author_cap_documents'],0)
    def test_schema_language_and_checksums(self):
        t='A short English parliamentary contribution.'
        d=dict(id='test-1',source='fixture',genre='speech',license='test fixture',text=t,sha256=build.HASH(t.encode()),url=None,words=build.wordcount(t),date=None,country=None)
        self.assertIsNone(build.check_doc(d,lambda d:True));self.assertEqual(build.check_doc(d,lambda d:False),'source_or_license_not_admitted')
        with self.assertRaises(ValueError):build.check_doc({**d,'words':111},lambda d:True)
        with self.assertRaises(ValueError):build.check_doc({**d,'sha256':'0'*64},lambda d:True)
    def test_normalization(self):
        self.assertEqual(build.normalized("THE cafe\u0301\n\nclosed."),build.normalized("the CAFÉ closed."))
    def test_cannot_use_unreviewed_manifest(self):
        with tempfile.TemporaryDirectory() as k:
            p=pathlib.Path(k)/'s.json'
            for doc in ({'files':[]},{'files':[{'path':'../escape','accepted_sources':['x'],'accepted_licenses':['x'],'rights_evidence_urls':['x']}]},):
                p.write_text(json.dumps(doc));self.assertRaises(ValueError,build.load_manifest,p)
if __name__=="__main__":unittest.main()

