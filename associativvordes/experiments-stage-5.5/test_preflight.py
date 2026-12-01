import copy, unittest
from preflight import read,HERE,evaluate_gate
class GateTests(unittest.TestCase):
    def setUp(self):
        self.f=read(HERE/'freeze.json')
        self.a=read(HERE.parent/'evaluation-stage-3.4/stage-3-acceptance.json')
        self.p=read(HERE.parent/'evaluation-stage-3.4/custodian-protocol.json')
        self.c=read(HERE.parent/'evaluation-stage-3.3/evaluation-config.json')
        self.stats={'groups':0};self.v={'independentReviews':0};self.s={}
    def run_gate(self):return evaluate_gate(self.f,self.a,self.p,self.stats,self.c,self.v,self.s)
    def test_real_gate(self):
        r=self.run_gate();self.assertEqual(len(r['blockers']),5);self.assertEqual(r['status'],'blocked');self.assertFalse(r['independentExecutionAuthorized'])
    def test_no_self_approval(self):
        self.f['approvedQuantitativeCriteria']=True;self.assertIn('SA03_quantitative_approval',self.run_gate()['blockers'])
    def test_missing_custodian(self):
        self.stats['groups']=100;self.f['independentTest']['certifiedGroups']=100
        self.assertIn('SA02_sealed_custodian',self.run_gate()['blockers'])
    def test_labels_not_enough(self):
        self.v['independentReviews']=1736
        self.assertIn('SA01_independent_validation',self.run_gate()['blockers'])
    def test_no_unsafe_cli(self):
        self.p['working_cli']['independent_test']=True
        with self.assertRaises(ValueError):self.run_gate()
    def test_even_eligible_no_local_release(self):
        self.a['scientific_acceptance']['status']='accepted';self.v['independentReviews']=1
        self.f['independentTest'].update(version='fixture',opaqueCommitment='fixture',custodian='fixture',accessLog='fixture',authorized=True,certifiedGroups=1)
        self.stats['groups']=1;self.p['sealed_executor_status']='available'
        self.f['approvedQuantitativeCriteria']=True;self.c['approval']['approved']=True
        self.s={'allRequiredSourcesAvailable':True,'unresolvedCriticalComponents':False}
        r=self.run_gate();self.assertEqual(r['status'],'eligible_for_separate_custodian_review_only');self.assertFalse(r['independentExecutionAuthorized'])
if __name__=='__main__':unittest.main()
