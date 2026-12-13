import json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from build import ROOT, PARENT, ro, sha, check, build


def unpack(root,tmp):
    with zipfile.ZipFile(root/'interal.zip') as archive:
        if archive.namelist()!=['interal.sqlite'] or archive.testzip():
            raise ValueError('ZIP')
        return Path(archive.extract('interal.sqlite',tmp))


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name)
        cls.parent=unpack(ROOT.parent/'d421',cls.root/'before')
        db=unpack(ROOT,cls.root/'after')
        cls.receipt=json.loads((ROOT/'receipt.json').read_text())
        if sha(cls.parent)!=PARENT or sha(db)!=cls.receipt['sha256'] or sha(ROOT/'schema.sql')!=cls.receipt['schema']:
            raise ValueError('digest')
        cls.c=sqlite3.connect(ro(db),uri=True)
        cls.addClassCleanup(cls.c.close)
        cls.c.execute('attach ? as parent',(ro(cls.parent),))

    def rows(self,sql):
        return self.c.execute(sql).fetchall()

    def test_integrity(self):
        check(self.c)
        for t,n in self.receipt['counts'].items():
            self.assertEqual(self.rows('select count(*) from '+t),[(n,)])

    def test_bad_reference(self):
        wrong=self.root/'wrong'
        wrong.write_bytes(b'wrong')
        self.assertRaises(ValueError,build,self.parent,wrong,self.root/'discard',False)
        self.assertFalse((self.root/'discard').exists())

    def test_locator(self):
        self.assertFalse(self.rows("""select id from history join et_record using(id)
            where locator->>'$.row' is not source_row"""))
        self.assertEqual(self.rows('''select count(*),count(distinct evidence_id) from
            (select evidence_id from et_citation union all select evidence_id from et_chain)'''),[(29078,29078)])
        self.assertEqual(self.rows('select count(article_id),count(*) from et_reference'),[(46799,49333)])
        self.assertFalse(self.rows("select 1 from et_chain where verification<>'source_assertion_not_scientific_validation'"))
        self.assertFalse(self.rows("select 1 from et_citation where verification<>'not_independently_reopened'"))

    def test_provenance(self):
        self.assertEqual(self.rows('''select count(*),count(archive_id),count(head),count(owner_decision)
               from record_path where active'''),[(8584,6982,2069,88)])
        self.assertEqual(self.rows('''select word from record_path where active and head is null and archive_id is null'''),
                         [('dandelion',)])
        self.assertEqual(self.rows("""select reading->>'$.line',reading->>'$.slot',reading->>'$.line_without_eol_sha256'
                    from decision where word='dandelion'"""),
                     [(243256,0,'967f9ab44e8f4ef20ef6e375412af28d42ae6e525887528e5edf4db466dfe0d0')])
        self.assertEqual(self.rows("select count(*) from record_path where active and word<>original_spelling"),[(16,)])

    def test_guards(self):
        self.assertEqual(self.rows('select count(*) from missing_reading'),[(66,)])
        self.assertEqual(self.rows('select count(*) from scope_review'),[(21,)])
        self.assertEqual(self.rows('select count(*) from supported_reading'),[(4,)])
        self.assertFalse(self.rows("select id from catalogue intersect select id from suspended"))
        self.assertFalse(self.rows("""select 1 from membership_register m join decision d using(family,language,lexeme,sense)
                           where d.status='excluded'"""))
        self.assertFalse(self.rows('select 1 from membership_register group by family,language,lexeme,sense having count(*)>1'))

    def test_no_scoring(self):
        for t, in self.rows("select name from sqlite_master where type in ('table','view')"):
            columns={r[1].lower() for r in self.rows('pragma table_info('+t+')')}
            self.assertFalse(columns.intersection('a f p ipm frequency score rank'.split()),t)


if __name__=='__main__':
    unittest.main()
