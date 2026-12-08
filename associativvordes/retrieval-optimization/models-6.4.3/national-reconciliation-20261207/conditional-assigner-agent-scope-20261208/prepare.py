"""Reconcile the assigner reading with the locked documentary and corpus receipts."""
import gzip,hashlib,json,sys
from pathlib import Path
w=Path('/tmp/next643')
f=w/'residual30/priority/findings.json'
a=json.loads(f.read_text())['findings']['assigner']
Q=w/'b63/remaining.jsonl.gz'
[x]=[x for x in map(json.loads,gzip.open(Q,'rt')) if x['reference']=='assigner\tnoun']
assert (a['census_key'],a['source'],a['glosses'],a['family'])==(x['census_key'],x['source'],x['slot']['glosses'],x['family'])
assert a['formation']=='From assign + -er.' and a['raw_loci_count']==1 and not a['normalized_source_exact_rows']
o=dict(census_key=x['census_key'],source=x['source'],scope_gloss=x['slot']['glosses'],source_equation=a['formation'],supplemental_source=a['supplemental_source'],raw_bnc_named_witness='CPH, documented common-noun use, exact previously archived source',raw_bnc_witness_count=1,approved_ipm_changed=False,documentary_url='https://github.com/landquart/interal/commit/b46cc9b6e0fc69f6f9dc74602651709ec2a40318',earlier_findings_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),recorded_model='stage643:model:sign:en:prefix:direction:ad',formation_model_key='sign:en:native-suffix:agent:-er',model_status='external_only_formation_defined_not_admitted',retains_agentive_suffix_after_root=True,first_formative='-er:agent',eligible_for_new_rank_only_after_separate_membership_and_frequency_validation=True)
(w/'b64/input.json').write_text(json.dumps(o,sort_keys=True,ensure_ascii=False)+'\n')
