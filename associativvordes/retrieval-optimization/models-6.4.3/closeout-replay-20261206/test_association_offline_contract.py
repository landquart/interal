import json,unittest
from association_offline_contract import canon,seal,verify

def fixture():
    ev=dict(state='source_unavailable',source_version=None,loci=[],R1=None,R123=None)
    return dict(candidate_form='exemplum',target_meaning='объект фиктивной проверки',language='fr',
                derivative='illustratif',lexeme_id='synthetic:lexeme',sense_id='synthetic:sense',
                derivative_meaning='exemple de test',
                SWOW=dict(derivative_to_target=ev.copy(),target_to_derivative=ev.copy()))
def transcripts(x):
    s=seal(x)
    def row(mod,id,n):
        return dict(model=mod,request_id=id,common_sha256=s['common_sha256'],request_prompt=s['common_prompt'],
                    generation={'synthetic_fixture':True},raw_response=canon(dict(Di=n,Pr=40,Sh=30,reason='test')))
    return dict(primary=row('qwen3-235b-a22b-fp8','test-1',75),reviewer=row('deepseek-test-revision','test-2',50))
class AssociationContractTest(unittest.TestCase):
    def test_strict_valid_bound_and_nominal(self):
        x=fixture(); result=verify(x,transcripts(x),expected_deepseek='deepseek-test-revision')
        self.assertEqual((result['valid_pair'],result['nominal_A'],result['A']), (True,75,[50,75]))
        self.assertFalse(result['global_certified'])
    def test_primary_answer_must_not_appear_in_reviewer_prompt(self):
        x=fixture(); pair=transcripts(x); pair['reviewer']['request_prompt']+=pair['primary']['raw_response']
        self.assertEqual(verify(x,pair,expected_deepseek='deepseek-test-revision')['A'],[0,100])
    def test_reject_invalid_values_and_no_repeat_request(self):
        for v in (101,-1,50.2,True,None):
            x=fixture(); pair=transcripts(x); pair['reviewer']['raw_response']=json.dumps(dict(Di=v,Pr=30,Sh=20,reason='test'))
            self.assertFalse(verify(x,pair,expected_deepseek='deepseek-test-revision')['valid_pair'])
        x=fixture(); pair=transcripts(x); pair['reviewer']['request_id']='test-1'
        self.assertFalse(verify(x,pair,expected_deepseek='deepseek-test-revision')['valid_pair'])
    def test_missing_data_does_not_create_zero(self):
        x=fixture()
        self.assertEqual(verify(x,{},expected_deepseek='deepseek-test-revision')['A'],[0,100])
        x['SWOW']['target_to_derivative']['R1']=0
        with self.assertRaises(ValueError):seal(x)
    def test_exact_reading_changes_prompt_digest(self):
        x=fixture(); a=seal(x); x['sense_id']='synthetic:other-sense'
        self.assertNotEqual(seal(x)['common_sha256'],a['common_sha256'])
