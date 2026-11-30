import json, os, unittest
from pathlib import Path
from build import rows, read, sha
class ProbabilityReview(unittest.TestCase):
    def setUp(self):
        self.out=Path(os.environ['STAGE32_OUTPUT'])
        self.q=rows(self.out/'probability-review-status.jsonl')
        self.d=rows(self.out/'probability-source-decisions.jsonl')
    def test_complete_status_ledger(self):
        self.assertEqual(len(self.q),582)
        self.assertEqual(len(self.d),212)
        self.assertEqual(len({r['candidate_id'] for r in self.q}),582)
        self.assertEqual(sum(r['review_status']=='not_reviewed' for r in self.q),370)
        self.assertEqual({r['decision_id'] for r in self.q if r['decision_id']},{r['id'] for r in self.d})
        self.assertTrue(all(not r['population_estimate_eligible'] for r in self.q))
    def test_evidence_tiers_and_scope(self):
        self.assertEqual(sum(r['source_text_reopened'] for r in self.d),12)
        self.assertEqual(sum(not r['source_text_reopened'] for r in self.d),200)
        self.assertTrue(all(r['split']=='development' and not r['gold_release'] and r['old_label_not_used_as_evidence'] for r in self.d))
        self.assertTrue(all(r['evidence'] and r['sense_id'] and r['lexeme_id'] for r in self.d))
        self.assertTrue(all(r['A'] is None and r['P'] is None for r in self.d))
    def test_separate_labels(self):
        ids=[]
        for k in ('confirmed','rejected','insufficient_evidence'):
            v=rows(self.out/('probability-'+k+'.jsonl'))
            self.assertTrue(all(r['membership_status']==k for r in v))
            ids.extend(r['id'] for r in v)
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),{r['id'] for r in self.d})
    def test_frequency_no_sense_imputation(self):
        v=rows(self.out/'probability-conditional-F.jsonl')
        self.assertEqual({r['case_id'] for r in v},{r['id'] for r in self.d})
        self.assertTrue(all(r['sense_IPM'] is None and r['A'] is None and r['P'] is None and 0<=r['F_min']<=r['F_max']<=100.00000001 for r in v))
        self.assertEqual(read(self.out/'probability-frequency-report.json')['source_count'],23)
    def test_pairwise_only(self):
        r=read(self.out/'representative-pairwise-review.json')
        self.assertEqual(r['class_id'],20)
        self.assertEqual(r['representative_global_status'],'insufficient_evidence')
        self.assertFalse(r['certified_sense_IPM'])
        self.assertGreater(r['members'][0]['F_min'],r['members'][1]['F_max'])
    def test_output_hashes(self):
        for n,h in read(self.out/'SHA256SUMS.json').items():
            self.assertEqual(sha(self.out/n),h)
