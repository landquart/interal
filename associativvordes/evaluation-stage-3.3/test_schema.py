import copy,json,hashlib,unittest,subprocess
from pathlib import Path
from jsonschema import Draft202012Validator
P=Path(__file__).parent
def h(n):return hashlib.sha256((P/n).read_bytes()).hexdigest()
SCHEMA=json.loads((P/'run-schema.json').read_text())
def fixture():
    # Entire envelope is a synthetic schema test, not a benchmark run.
    v=h('control-cases.json')
    return {'schema_version':'3.3-v1','run_id':'fixture-schema-contract','stage':'reference_fixture','purpose':'fixture',
       'locks':{'code_sha':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'config_sha256':h('evaluation-config.json'),'catalog_sha256':h('metric-catalog.json'),'methodology_sha256':None,'source_lock_sha256':h('input-lock.json'),'frame_sha256':v,'label_version':'synthetic','group_manifest_sha256':v,'seed':'fixture'},
       'environment':{'hardware':{},'os':'fixture','runtime':{},'cache_state':'not_applicable','concurrency':1,'workload_sha256':v},
       'scope':{'frame_id':'synthetic-01','frame_kind':'synthetic','label_tier':'synthetic','family_count':0,'group_count':0,'language_coverage':[],'sampling_design':{},'independent_design_certified':False},
       'metric_records':[{'metric_id':'11.01.precision','aggregation':'diagnostic','stratum':{},'unit':'synthetic proposition','label_tier':'synthetic','status':'undefined','value':None,'denominator':0,'numerator':0,'known_count':0,'unknown_count':0,'independent_groups':0,'coverage':None,'confidence_interval':None,'identification_bounds':None,'reason':'zero denominator','frame_id':'synthetic-01'}],
       'hard_gates':[],'quantitative_gates':[],'decision':{'status':'fixture_only','reason':'synthetic schema test','approved_protocol':False,'approved_production':False},'holdout':{'sealed':False,'labels_accessed_by_developer':False,'custodian_attestation':None,'evaluation_count':0}}
class Schema(unittest.TestCase):
    def setUp(self):self.validator=Draft202012Validator(SCHEMA)
    def test_schema(self):
        Draft202012Validator.check_schema(SCHEMA)
        self.validator.validate(fixture())
    def test_unknown_not_numeric(self):
        a=fixture();a['metric_records'][0]['value']=0
        self.assertFalse(self.validator.is_valid(a))
    def test_false_holdout_rejected(self):
        a=fixture();a['purpose']='independent_final'
        self.assertFalse(self.validator.is_valid(a))
    def test_leakage_requires_block(self):
        a=fixture();a['holdout']['labels_accessed_by_developer']=True
        self.assertFalse(self.validator.is_valid(a))
        a['decision']['status']='blocked';self.validator.validate(a)
    def test_acceptance_rejects_unapproved(self):
        a=fixture();a['decision']['status']='accepted'
        self.assertFalse(self.validator.is_valid(a))
    def test_hard_pass_requires_zero(self):
        a=fixture();a['hard_gates']=[{'gate_id':'G01','status':'pass','violations':1,'scope':'fixture','evidence':[]}]
        self.assertFalse(self.validator.is_valid(a))
    def test_measured_requires_value(self):
        a=fixture();a['metric_records'][0]['status']='measured'
        self.assertFalse(self.validator.is_valid(a))
