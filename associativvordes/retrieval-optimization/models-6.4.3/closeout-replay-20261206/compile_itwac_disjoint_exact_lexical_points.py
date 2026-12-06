import gzip,hashlib,json
from pathlib import Path
O=Path(__file__).parent
rows={}
for n in (5,6,7):
 a,b=(O/f'stage643-itwac-exact-{n}-{i}.jsonl.gz' for i in (1,2))
 assert a.read_bytes()==b.read_bytes()
 for x in map(json.loads,gzip.open(a,'rt')):
  assert x['lexeme'] not in rows;rows[x['lexeme']]=x
raw=''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in (rows[i] for i in sorted(rows)))
blob=gzip.compress(raw.encode(),mtime=0); print(len(rows),hashlib.sha256(blob).hexdigest())
(O/'stage643-itwac-exact-5-7-combined.jsonl.gz').write_bytes(blob)
