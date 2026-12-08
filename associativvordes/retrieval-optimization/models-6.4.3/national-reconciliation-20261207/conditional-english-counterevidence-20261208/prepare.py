import gzip,hashlib,json
from pathlib import Path
src=Path('b69/remaining.jsonl.gz')
plan=json.loads(Path('b70/plan.json').read_text())
inventory=json.loads(Path('b70/inventory.json').read_text())
H=lambda x: hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
idx={(x['census_key'],tuple(x['source'])):x for x in inventory['scopes']}
d={}
for x in map(json.loads,gzip.open(src,'rt')):
 s=x['source']; k=x['census_key']+':'+str(s[2])
 matched=plan.get(x['reference'].split('\t')[0]+':'+str(s[2]))
 if not matched:continue
 r=idx[(x['census_key'],tuple(s))]
 assert r['reference']==x['reference'] and r['family']==x['family']
 d[k]=dict(matched,census_key=x['census_key'],reference=x['reference'],source=s,family=x['family'],source_gloss=x['slot']['glosses'],source_slot_sha256=H(x['slot']),rank=r,disposition='remain_open',admission=False,ranking_changed=False,frequency_changed=False)
assert len(d)==len(plan)==5
Path('b70/input.json').write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
