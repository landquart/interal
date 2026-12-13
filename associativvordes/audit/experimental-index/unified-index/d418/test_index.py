"""Check the distributed ZIP without requiring private inputs."""
import json, sqlite3, tempfile, unittest, zipfile
from build import ROOT, PARENT, RU, sha, ro, locked, STRUCTURE, GER_EXTRACT, EXPECTED


class Index(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        receipt = json.loads((ROOT/'receipt.json').read_text())
        with zipfile.ZipFile(ROOT/'interal.zip') as archive:
            if archive.namelist()!=['interal.sqlite'] or archive.testzip():
                raise ValueError('invalid ZIP')
            db = archive.extract('interal.sqlite',tmp.name)
        from pathlib import Path
        if sha(Path(db))!=receipt['sha256'] or receipt['parent']!=PARENT or receipt['counts']!=EXPECTED:
            raise ValueError('receipt')
        cls.db = sqlite3.connect(ro(Path(db)),uri=True)
        cls.addClassCleanup(cls.db.close)
        cls.q = cls.db.execute

    def rows(self, sql):
        return self.q(sql).fetchall()

    def test_counts(self):
        for name,n in EXPECTED.items():
            self.assertEqual(self.rows('select count(*) from '+name),[(n,)],name)

    def test_integrity(self):
        self.assertEqual(self.rows('pragma integrity_check'),[('ok',)])
        self.assertEqual(self.rows('pragma foreign_key_check'),[])
        self.assertEqual(self.rows('select count(*),count(distinct id) from provenance'),[(8584,8584)])

    def test_locks(self):
        data = locked('structural.json.gz', STRUCTURE)
        self.assertEqual(data['parent'],PARENT)
        self.assertEqual(sha(ROOT/'ru.tsv'), RU)
        for t,k in [('decision','decisions'),('correction','corrections'),('reading_alias','alias'),
                    ('archive_decision','archive'),('intake_record','intake'),('witness','evidence'),('archive_note','notes')]:
            self.assertEqual(self.rows('select * from '+t+' order by 1'),list(map(tuple,data[k])),t)

    def test_owner(self):
        self.assertEqual(self.rows('select status,count(*),count(current_id) from decision_path group by status order by status'),
                         [('eligible',88,88),('excluded',15,0)])
        self.assertFalse(self.rows("""select 1 from decision join catalogue using(family,language,lexeme,sense)
                               where status='excluded'"""))
        self.assertEqual(self.rows('select count(*) from prior_link where decision_id is null'),[(49,)])
        self.assertFalse(self.rows('select 1 from owner_link where decision_id is null'))
        self.assertFalse(self.rows('select owner_id,target_id,archive_id from prior_link except select owner_id,target_id,archive_id from owner_link'))

    def test_transfers(self):
        self.assertEqual(set(self.rows("""select word,substr(original_family,13),substr(current_family,22) from transfers""")),
                         {('citoyen','civ','cit'),('Donator','da','don'),('donation','da','don'),
                          ('Justiz','jur','just'),('justicia','jur','just')})
        self.assertFalse(self.rows('select * from archive_transfers except select * from transfers'))

    def test_unbound(self):
        self.assertEqual(self.rows("select word,model from catalogue where kind='owner_unbound'"),[('héritage',None)])
        self.assertEqual(self.rows('select count(*) from alternative'),[(2,)])
        self.assertEqual(self.rows('select count(*) from coverage'),[(690,)])

    def test_intake(self):
        self.assertFalse(self.rows('select 1 from intake_outside_catalogue join catalogue using(family,language,lexeme,sense)'))
        self.assertFalse(self.rows('select id,decision_id from intake except select id,decision_id from intake_record'))
        self.assertFalse(self.rows('select intake.id,value from intake,json_each(evidence_ids) except select * from witness_link'))
        self.assertFalse(self.rows('select id,evidence_id from archive_note except select * from witness_link'))

    def test_alternate_edition(self):
        self.assertEqual(self.rows("select count(*) from catalogue where gloss is null"),[(66,)])
        self.assertEqual(self.rows("""select count(*) from reading_guide where edition_status='different_edition'
                        and length(response_hash)=64 and length(ru_translation)>0 and json_valid(alternate_gloss)"""),[(66,)])

    def test_sources(self):
        g = locked('german.json.gz',GER_EXTRACT)
        for k,i,n,j,h,glosses in g['checked']:
            r = self.q("""select source_edition,source_line,sense_offset,row_hash,glosses from national_dictionary
                      where census_id=? and slot=? and de_row_verified=1""",(k,i)).fetchone()
            self.assertEqual((*r[:4],json.loads(r[4])),(g['source'],n,j,h,glosses))
        self.assertEqual(self.rows('select sum(de_row_verified),count(editorial_gloss) from national_dictionary'),[(517,4)])
        self.assertFalse(self.rows("""select 1 from national n join national_reading r using(census_id,slot)
                     where json_array(source_edition,source_line,sense_offset,row_hash,dictionary_id)<>json(n.source)"""))

    def test_deferred(self):
        self.assertEqual(self.rows('select sum(scope_count) from proposed_models'),[(58,)])
        self.assertEqual(self.rows("select count(*) from open_review where status='undecided' and model is null"),[(21,)])


if __name__=='__main__':
    unittest.main()
