"""Structural regression tests, no network or scoring."""
import sqlite3,unittest,zipfile,tempfile,hashlib
from pathlib import Path
class Index(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parent
        uri=lambda p:p.as_uri()+'?mode=ro'
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=Path(tmp.name)/'interal.sqlite'
        with zipfile.ZipFile(root/'interal.zip') as archive:
            self.assertEqual(archive.namelist(),['interal.sqlite'])
            db.write_bytes(archive.read('interal.sqlite'))
        self.assertEqual(hashlib.sha256(db.read_bytes()).hexdigest(),'c0a4b06582e8025cfee3e6f0ecbff12217d4c2ec50d01aab8021303a3eec32b4')
        self.c=sqlite3.connect(uri(db),uri=True)
        self.addCleanup(self.c.close)
        self.c.execute('attach ? as prior',(uri(root.parent/'d416/interal.sqlite'),))
    def rows(self,s):return self.c.execute(s).fetchall()
    def test_preserved(self):
        for t, in self.rows("select name from prior.sqlite_master where type='table'"):
            for a,b in [('main','prior'),('prior','main')]:
                self.assertFalse(self.rows(f'select * from {a}.{t} except select * from {b}.{t}'),t)
        self.assertFalse(self.rows('select * from prior.catalogue except select * from main.catalogue'))
        self.assertEqual(self.rows("select word,family,kind,model from (select * from main.catalogue except select * from prior.catalogue)"),[('héritage','et11:family:hered','owner_unbound',None)])
    def test_integrity(self):
        self.assertEqual(self.rows('pragma integrity_check'),[('ok',)])
        self.assertFalse(self.rows('pragma foreign_key_check'))
        self.assertEqual(self.rows('select count(*),count(distinct id) from provenance'),[(8584,8584)])
        self.assertEqual(self.rows('select sum(models),sum(bindings),sum(bases),sum(unbound_count) from coverage'),[(4007,8188,395,1)])
    def test_alternatives(self):
        self.assertEqual({m.split(':')[-1] for m, in self.rows('select model from alternative')},{'hereditare','hereditas'})
        self.assertFalse(self.rows('select id from unbound intersect select id from entry'))
    def test_archive(self):
        self.assertEqual(self.rows('select count(*),count(successor) from lineage'),[(568,33)])
        self.assertEqual(dict(self.rows('select word,current_family from transfers')),dict(Donator='stage64:owner-family:don',donation='stage64:owner-family:don',Justiz='stage64:owner-family:just',justicia='stage64:owner-family:just'))
        self.assertFalse(self.rows('select original_id from transfers intersect select id from catalogue'))
    def test_locators(self):
        self.assertEqual(self.rows('select count(*),count(distinct target_id) from owner_link'),[(88,88)])
        self.assertEqual(self.rows('select count(*) from missing_reading where json_array_length(source_loci)>0'),[(66,)])
        self.assertFalse(self.rows('select id from intake where active=0 intersect select id from catalogue'))
        self.assertFalse(self.rows('select id from suspended intersect select id from catalogue'))
    def test_exact_aliases(self):
        self.assertEqual(self.rows("select word from provenance where link_type='existing_binding_alias' order by 1"),[('giudizio',),('mensurable',)])
        self.assertFalse(self.rows("select owner_id from owner_link where link_type='prior_owner_lexeme_locator' and decision_id is not null"))
if __name__=='__main__':unittest.main()
