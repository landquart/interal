import json, tempfile, unittest
from pathlib import Path
from build import near_prefix, fold, norm, uid, idx, STAT
class Test(unittest.TestCase):
    def test_distance(self):
        self.assertTrue(near_prefix('regulate','regul'))
        self.assertTrue(near_prefix('regal','regul'))
        self.assertFalse(near_prefix('son','son'))
        self.assertFalse(near_prefix('bread','regul'))
    def test_retrieval_not_identity(self):
        self.assertEqual(fold('Formal'),fold('formal'))
        self.assertNotEqual(uid('lexeme','de','Formal','noun','chemical'),uid('lexeme','de','formal','adj','form'))
        self.assertEqual(fold('salé'),fold('sale'))
    def test_unique(self):
        with self.assertRaises(AssertionError): idx([{'id':'x'},{'id':'x'}])
    def test_unknown_not_negative(self):
        self.assertNotEqual('insufficient_evidence','rejected')
        self.assertIn('conflicting_information',STAT)
    def test_generated(self):
        import os
        d=Path(os.environ['STAGE32_OUTPUT'])
        def j(n):return json.loads((d/n).read_text())
        def r(n):return [json.loads(x) for x in (d/n).read_text().splitlines()]
        report=j('report.json'); a=r('reviewed.jsonl'); rel=r('relations.jsonl'); frame=r('candidate-frame.jsonl'); sample=r('probability-review-queue.jsonl'); ledger=r('source-status-ledger.jsonl')
        self.assertEqual(len(ledger),13240)
        self.assertEqual(sum(x['scientific_status']=='confirmed' for x in ledger),2)
        self.assertFalse(any(x['scientific_status']=='rejected' for x in ledger))
        self.assertEqual(len({x['id'] for x in frame}),len(frame))
        self.assertEqual(len({x['candidate_id'] for x in sample}),len(sample))
        self.assertTrue(all(x['status']=='not_reviewed' for x in frame+sample))
        self.assertTrue(set(x['candidate_id'] for x in sample)<=set(x['id'] for x in frame))
        for x in sample:self.assertAlmostEqual(x['inclusion_probability'],x['stratum_n']/x['stratum_N'])
        self.assertTrue(all(x['split'] in ('development','quarantine') for x in a+rel))
        self.assertTrue(all(not x['gold_release'] for x in a+rel))
        self.assertTrue(all(x['sense_IPM'] is None and x['A'] is None and x['P'] is None for x in a))
        self.assertEqual(report['independent_test']['families'],0)
        self.assertEqual(report['source_link_issues'],0)
        self.assertEqual(set(report['development_by_language']),{'en','de','fr','es','it','ru'})
        self.assertTrue(all(v.get('confirmed',0)>0 and v.get('rejected',0)>0 for v in report['development_by_language'].values()))
        self.assertFalse(j('conditional-ranking.json')['sense_specific_representative_status']=='confirmed')
        for n,status in [('membership-positive.jsonl','confirmed'),('membership-negative.jsonl','rejected')]:
            self.assertTrue(all(x['membership_status']==status and x['split']=='development' for x in r(n)))
        self.assertTrue(all(x['membership_status'] not in {'confirmed','rejected'} for x in r('membership-unresolved.jsonl')))
        self.assertEqual(sum(len(r(n)) for n in ('membership-positive.jsonl','membership-negative.jsonl','membership-unresolved.jsonl','membership-quarantine.jsonl')),len(a))
        freq=j('frequency-report.json')
        self.assertEqual(freq['source_count'],23)
        self.assertEqual(freq['sense_IPM_certified'],0)
        self.assertEqual(len(r('reviewed-conditional-F.jsonl')),len(a))
        self.assertTrue(all(0<=x['F_min']<=x['F_max']<=100.00000001 for x in r('reviewed-conditional-F.jsonl')))
        import hashlib
        for n,h in j('SHA256SUMS.json').items():self.assertEqual(hashlib.sha256((d/n).read_bytes()).hexdigest(),h)
if __name__=='__main__':unittest.main()
