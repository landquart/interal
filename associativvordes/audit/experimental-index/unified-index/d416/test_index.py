"""Run against the published structural file in this directory."""
import unittest,sqlite3
from unpack import ROOT
class Index(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect((ROOT/'interal.sqlite').as_uri()+'?mode=ro',uri=True)
        self.addCleanup(self.db.close)
    def rows(self,sql):
        return self.db.execute(sql).fetchall()
    def test_structure(self):
        self.assertEqual(self.rows('pragma integrity_check'),[('ok',)])
        self.assertFalse(self.rows('pragma foreign_key_check'))
        self.assertEqual(self.rows('select count(*),sum(models),sum(bindings),sum(bases) from family_language'),[(690,4007,8188,395)])
    def test_separation(self):
        self.assertFalse(self.rows('select id from catalogue intersect select id from suspended'))
        self.assertFalse(self.rows('select id from entry intersect select id from bases'))
        self.assertEqual(self.rows('select count(*) from entry where gloss is null'),[(66,)])
        self.assertEqual(self.rows('select count(*) from suspended'),[(12,)])
    def test_no_scores(self):
        for name, in self.rows("select name from sqlite_master where type in ('table','view')"):
            cols={r[1].lower() for r in self.rows('pragma table_info('+name+')')}
            self.assertFalse(cols.intersection('a f pe p di pr sh ipm frequency score rank'.split()))
    def test_collisions(self):
        self.assertEqual(self.rows('select count(*),sum(bindings),sum(lexemes),sum(lexemes>1) from model_word'),[(7734,8188,7784,49)])
        self.assertFalse(self.rows('select model,word from model_word group by 1,2 having count(*)>1'))
        self.assertFalse(self.rows('select distinct model,word from entry except select model,word from model_word'))
    def test_decisions(self):
        self.assertEqual(self.rows('select language,count(*) from nonadmitted group by language order by 1'),[('de',4),('en',17)])
        self.assertFalse(self.rows("select * from nonadmitted where status<>'undecided' or model is not null"))
    def test_alias(self):
        self.assertEqual(self.rows('select count(*) from entry join model_alias on original_model=alias and model=canonical'),[(1,)])
if __name__=='__main__':unittest.main()
