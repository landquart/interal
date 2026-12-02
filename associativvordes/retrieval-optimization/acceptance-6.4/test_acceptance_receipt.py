import json,pathlib,unittest
R=json.loads(pathlib.Path(__file__).with_name('acceptance-receipt.json').read_text())
class AcceptanceReceipt(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(sum(R['review_counts'].values()),654)
        self.assertEqual(R['remaining_scopes'],567)
        self.assertEqual(sum(R['decision_counts'].values()),319)
        self.assertEqual(sum(R['model_states'].values()),4362)
        self.assertEqual(R['unresolved_evidence_references'],[])
    def test_retrieval(self):
        for frame in ('retrieval_by_split','retrieval_by_language'):
            self.assertEqual(sum(x[0] for x in R[frame].values()),7844)
            self.assertEqual(sum(x[1] for x in R[frame].values()),8844)
        self.assertEqual(R['retrieval_misses'],1000)
    def test_fail_closed(self):
        self.assertFalse(R['stage64_complete'])
        self.assertFalse(R['production_changed'])
        self.assertFalse(R['independent_test_available'])
        for key in ('membership_precision','membership_recall','membership_f1'):
            self.assertIsNone(R[key])
        self.assertEqual(R['closed_models'],0)
        self.assertEqual(R['selected_representatives'],0)
