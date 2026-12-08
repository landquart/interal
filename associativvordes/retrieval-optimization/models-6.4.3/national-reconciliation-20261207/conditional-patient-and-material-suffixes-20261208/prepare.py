"""Re-use exact proposal proofs for two single-reading typed headwords."""
import gzip,json,hashlib,sqlite3
from pathlib import Path
w=Path('/tmp/next643')
f=w/'b61/input.json'
a=json.loads(f.read_text())
Q=w/'b64/remaining.jsonl.gz'
D={}
C=sqlite3.connect(next((w/'b64').glob('build1.*/index.sqlite')).resolve().as_uri()+'?immutable=1',uri=True)
for x in map(json.loads,gzip.open(Q,'rt')):
 if x['reference'] not in ('injectate\tnoun','suspendee\tnoun'):continue
 k=x['census_key']+':'+str(x['source'][2]);p=a[k]
 assert p['source']==x['source'] and p['reference']==x['reference'] and p['source_gloss']==x['slot']['glosses']
 f0,suf,role=(x['family'].split(':')[-1],p['immediate_boundary']['suffix'],p['immediate_boundary']['semantic_role'])
 D[x['reference']]=dict(census_key=x['census_key'],source=x['source'],scope_gloss=x['slot']['glosses'],source_equation=p['source_equation'],earlier_proposal_digest=hashlib.sha256(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),earlier_proposal=p,recorded_model=p['earlier_member']['model'],formation_model_key=f'{f0}:en:native-suffix:{role}:{suf}',model_status='external_only_formation_defined_not_admitted',retains_agentive_suffix_after_root=True,first_formative=suf+':'+role,eligible_for_new_rank_only_after_separate_membership_and_frequency_validation=True)
assert len(D)==2
(w/'b65/input.json').write_text(json.dumps(D,sort_keys=True,ensure_ascii=False)+'\n')
