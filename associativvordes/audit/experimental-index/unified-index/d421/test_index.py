import json, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from build import ROOT, PARENT, ro, sha, check, build, REPORT, KINDS


def unpack(root,tmp):
    with zipfile.ZipFile(root/'interal.zip') as archive:
        if archive.namelist()!=['interal.sqlite'] or archive.testzip():
            raise ValueError('ZIP')
        return Path(archive.extract('interal.sqlite',tmp))


class Reading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name)
        cls.parent=unpack(ROOT.parent/'d420',cls.root/'before')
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

    def test_modified_review(self):
        changed=self.root/'changed.md'
        changed.write_text(REPORT.read_text(encoding='utf-8').replace('stade','stage'))
        self.assertRaises(ValueError,build,self.parent,self.root/'wrong-source.db',False,changed)

    def test_key(self):
        self.assertEqual(self.rows('''select word,slot,sense_offset from scope_review where slot<>sense_offset order by section'''),
                         [('stade',8,0),('sally',11,0)])
        self.assertEqual(self.rows('select count(distinct article_key),count(distinct reading_key) from supported_reading'),[(3,4)])

    def test_cases(self):
        self.assertEqual(dict(self.rows('select kind,count(*) from scope_review group by kind')),KINDS)
        self.assertEqual(self.rows('select word,sense_offset,family from supported_reading order by section'),
               [('self-interruption',0,'et11:family:rup'),('Tensid',0,'et11:family:tend'),
                ('eruptiv',0,'et11:family:rup'),('eruptiv',1,'et11:family:rup')])
        self.assertEqual(self.rows("select source_line,kind from scope_review where word='sally' order by section"),
                        [(31012,'other_branch'),(31017,'path_open')])

    def test_separation(self):
        self.assertEqual(self.rows('select count(*),sum(active) from membership_register'),[(8648,8584)])
        self.assertEqual(self.rows('select count(*) from nonadmitted'),[(21,)])
        self.assertFalse(self.rows('select 1 from scope_review where model is not null'))
        self.assertFalse(self.rows("select 1 from scope_sources where url not like 'http%'"))
        self.assertEqual(self.rows('select count(distinct section) from scope_sources'),[(21,)])

    def test_no_scoring(self):
        for t, in self.rows("select name from sqlite_master where type in ('table','view')"):
            columns={r[1].lower() for r in self.rows('pragma table_info('+t+')')}
            self.assertFalse(columns.intersection('a f p ipm frequency score rank'.split()),t)


if __name__=='__main__':
    unittest.main()
