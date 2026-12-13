import json, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from build import ROOT, PARENT, ro, sha, check, inputs, build


def unpack(root,tmp):
    with zipfile.ZipFile(root/'interal.zip') as archive:
        if archive.namelist()!=['interal.sqlite'] or archive.testzip():
            raise ValueError('ZIP')
        return Path(archive.extract('interal.sqlite',tmp))


class Formation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name)
        cls.parent=unpack(ROOT.parent/'d419',cls.root/'before')
        db=unpack(ROOT,cls.root/'after')
        cls.receipt=json.loads((ROOT/'receipt.json').read_text())
        if sha(cls.parent)!=PARENT or sha(db)!=cls.receipt['sha256']:
            raise ValueError('digest')
        cls.c=sqlite3.connect(ro(db),uri=True)
        cls.addClassCleanup(cls.c.close)
        cls.c.execute('attach ? as parent',(ro(cls.parent),))

    def rows(self,sql):
        return self.c.execute(sql).fetchall()

    def test_build(self):
        dest=self.root/'rebuilt.db'
        result=build(self.parent,dest,True)
        self.assertFalse(dest.exists())
        if sqlite3.sqlite_version==self.receipt['sqlite']:
            self.assertEqual(self.receipt,result)

    def test_broken_input(self):
        bad=self.root/'wrong'
        bad.write_bytes(b'wrong')
        out=self.root/'discard'
        self.assertRaises(ValueError,build,bad,out,False)
        self.assertFalse(out.exists())
        self.assertRaises(FileExistsError,build,self.parent,bad,False)
        self.assertEqual(bad.read_bytes(),b'wrong')

    def test_integrity(self):
        check(self.c)

    def test_replay(self):
        for t,rows in inputs().items():
            self.assertCountEqual(self.rows('select * from '+t),list(map(tuple,rows)),t)

    def test_alias(self):
        self.assertEqual(self.rows('''select word,first_component,recorded_model,current_model from anchor_path
            where recorded_model<>current_model'''),[('veracious','-ax','stage643:model:ver:en:latin-pivot:uerax',
            'stage643:model:ver:en:latin-pivot:verax')])
        self.assertEqual(self.rows('select count(*) from (select distinct census_id,slot,membership from anchor_path)'),[(4707,)])

    def test_totals(self):
        self.assertEqual(self.rows('select sum(proofs),sum(anchor_links),sum(routes),sum(earlier_links) from formation_history'),
                         [(4068,6866,2127,4128)])
        self.assertEqual(self.rows('select count(distinct source_table),count(distinct record_hash) from earlier_evidence'),
                         [(76,3963)])
        self.assertEqual(self.rows('select sum(explicit_coordinates) from formation_proof'),[(2297,)])

    def test_holds(self):
        self.assertEqual(self.rows('select count(*) from (select distinct census_id,slot from hold_path)'),[(1278,)])
        self.assertEqual(self.rows('''select word,count(*) from hold_path group by census_id,slot
                        having count(*)>1'''),[('absolute state',2)])
        self.assertFalse(self.rows('''select census_id,slot from hold_path except
                      select census_id,slot from national where status='prior_exact_scope_hold' '''))

    def test_separation(self):
        self.assertEqual(self.rows('select count(model),count(conditional_model),count(editorial_gloss) from formation_history'),
                         [(4473,900,4)])
        self.assertFalse(self.rows('''select 1 from formation_history where
               status in ('owner_excluded_reviewed_scope','prior_exact_scope_hold','undecided') and model is not null'''))
        self.assertFalse(self.rows("select 1 from overlay_reference where url not like 'https://%'"))

    def test_no_scoring(self):
        for t, in self.rows("select name from sqlite_master where type in ('table','view')"):
            columns={r[1].lower() for r in self.rows('pragma table_info('+t+')')}
            self.assertFalse(columns.intersection('a f p ipm frequency score rank'.split()),t)


if __name__=='__main__':
    unittest.main()
