import gzip,hashlib,json
from pathlib import Path
src=Path('b70/remaining.jsonl.gz')
out=json.loads(Path('b71/receipts.json').read_text())
rows={v['stable_sense_id']:v for v in out['rows']}
H=lambda x: hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
d={}
for x in map(json.loads,gzip.open(src,'rt')):
 s=x['source'];k=x['census_key']+':'+str(s[2])
 if s[4] not in rows:continue
 r=rows[s[4]]; assert (r['reference'],r['family'],r['source_slot'])==(x['reference'],x['family'],s[2])
 d[k]=dict(census_key=x['census_key'],reference=x['reference'],source=s,family=x['family'],source_gloss=x['slot']['glosses'],source_slot_sha256=H(x['slot']),sources=r['sources'],route_comparison=r,disposition='remain_open',admission=False,ranking_changed=False,frequency_changed=False)
assert len(d)==4
Path('b71/input.json').write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
