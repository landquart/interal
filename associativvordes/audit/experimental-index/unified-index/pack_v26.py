import gzip,hashlib,json,base64,sqlite3
from pathlib import Path
src=Path('v26/stage642-model-frequency-handoff.jsonl.gz')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='56ade3ad8a6a2c07f1453f09ac349f31c7b9fbbf9d8922ffa231a4185b34bdb5'
c=sqlite3.connect('file:result.db?mode=ro',uri=True)
fields=['id','lexeme_id','sense_id','family','language','word','source_loci','decision_id']
def key(row):
 return [row.get(k) for k in fields]
a={i:key(json.loads(p)) for i,p in c.execute('select id,payload from intake_identity')}
rows=list(map(json.loads,gzip.open(src)))
assert len(rows)==len(a)==2133 and all(a[x['id']]==key(x) for x in rows)
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
out=enc([hashlib.sha256(enc([a[i] for i in sorted(a)])).hexdigest(),[[a,b] for i,a,b in sorted((x['id'],n,x['gloss']) for n,x in enumerate(rows,1))]])
print(hashlib.sha256(out).hexdigest())
Path('v26.b64').write_bytes(base64.b64encode(gzip.compress(out,mtime=0)))
