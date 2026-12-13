import json, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from build import ROOT, PARENT, ro, sha, check, inputs, build


def unpack(root,tmp):
    with zipfile.ZipFile(root/'interal.zip') as archive:
        if archive.namelist()!=['interal.sqlite'] or archive.testzip():
            raise ValueError('ZIP')
        return Path(archive.extract('interal.sqlite',tmp))


class Intake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name)
        cls.parent=unpack(ROOT.parent/'d418',cls.root/'before')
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

    def test_no_duplicates(self):
        self.assertFalse(self.rows('''select 1 from membership_register
            group by family,language,lexeme,sense having count(*)>1'''))
        self.assertFalse(self.rows('select id from membership_register intersect select id from suspended'))
        self.assertEqual(self.rows('select count(*) from membership_register where active=0 and gloss is null'),[(5,)])

    def test_history(self):
        self.assertEqual(self.rows('select count(*) from intake_origin where no_automatic_transfer'),[(4,)])
        self.assertEqual(self.rows('select count(distinct id) from prior_hold'),[(24,)])
        self.assertEqual(self.rows('''select count(*) from intake_detail d join intake i using(id)
             join intake j on j.id=d.previous_membership where
             (i.family,i.language,i.head,i.lexeme)=(j.family,j.language,j.head,j.lexeme)'''),[(25,)])

    def test_reading(self):
        self.assertEqual(self.rows("""select word,admitted_reading,held_reading,active from reading_boundary
             join intake using(id)"""),[('panificador','пекарь (тот, кто печёт хлеб)','устройство для выпечки хлеба',0)])
        self.assertEqual(self.rows("""select word,original_family,family from intake_path
              where disposition='separate_family_scope' order by word"""),
              [(w,'et11:family:da','stage64:owner-family:don') for w in ['donar','donare']])

    def test_anchors(self):
        self.assertEqual(set(self.rows("""select distinct word,source_word from evidence_path
                 where label_match='different_label'""")),
              {('лаборантская','лаборантский'),('эквивалентность','эквивалентный'),
               ('эквивалентно','эквивалентный'),('Konventionalität','konventionell')})

    def test_no_scoring(self):
        for t, in self.rows("select name from sqlite_master where type in ('table','view')"):
            columns={r[1].lower() for r in self.rows('pragma table_info('+t+')')}
            self.assertFalse(columns.intersection('a f p ipm frequency score rank'.split()),t)


if __name__=='__main__':
    unittest.main()
