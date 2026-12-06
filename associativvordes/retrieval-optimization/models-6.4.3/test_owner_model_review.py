import unittest,json,gzip,hashlib,os,sqlite3
from pathlib import Path
from review_rules import R
from prepare_owner_review import INDEX_SHA,QUEUE_SHA
class OwnerReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(os.environ.get('OWNER_REVIEW_DELTA',Path(__file__).with_name('owner-model-review.jsonl.gz')))
        cls.rows=list(map(json.loads,gzip.open(p,'rt')))
    def test_exact_39(self):
        self.assertEqual(len(self.rows),39);self.assertEqual(len({r['scope'] for r in self.rows}),39);self.assertEqual(len(R),39)
    def test_original_decisions(self):
        for r in self.rows:
            self.assertEqual(r['owner_decision']['status'],'eligible');self.assertEqual(r['original_owner_membership']['scope'],r['family']);self.assertFalse(r['membership_changed']);self.assertFalse(r['frequency_transferred']);self.assertFalse(r['global_certified'])
    def test_distinct_lexical_identity(self):
        self.assertEqual(len({(r['lexeme'],r['sense'],r['family'],r['language']) for r in self.rows}),39)
    def test_aliases(self):
        a=[r for r in self.rows if r['alias_target']];self.assertEqual({r['word'] for r in a},{'giudizio','mensurable'});self.assertTrue(all(r['first_component_proven'] for r in a))
    def test_conflict_retains_competition(self):
        a=[r for r in self.rows if not r['first_component_proven']];self.assertEqual(len(a),1);r=a[0];self.assertEqual(r['word'],'héritage');self.assertIsNone(r['documented_model']);self.assertEqual(len(r['alternative_models']),2);self.assertEqual(sum(m['preferred'] for m in r['alternative_models']),1)
    def test_canonical_scope(self):
        for r in self.rows:
            if r['documented_model']:
                self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].rsplit(':',1)[-1]+':'+r['language']+':'));self.assertTrue(r['documented_first_component']);self.assertTrue(all(w['component']==r['documented_first_component'] for w in r['prior_model_witnesses']))
    def test_source_locators(self):
        for r in self.rows:
            self.assertTrue(r['original_owner_membership']['source_reading']);self.assertTrue(r['chain']);self.assertTrue(r['latin_evidence'] or r['additional_sources'] or r['original_proposal']['payload'].get('chain'))
    def test_new_bindings(self):
        self.assertEqual(sum(r['review_status']=='documented' for r in self.rows),36)
if __name__=='__main__':unittest.main()
