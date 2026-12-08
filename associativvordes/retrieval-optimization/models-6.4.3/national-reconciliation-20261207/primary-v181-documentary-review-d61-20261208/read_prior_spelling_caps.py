import sqlite3,json,collections,sys,hashlib
from pathlib import Path
src=Path(sys.argv[1]); digest=hashlib.sha256(src.read_bytes()).hexdigest()
if digest != 'c224b3acac9768568b956ba8a790904539c9d23286305c58766daaf47150bfbe':
 raise SystemExit('unexpected prior frequency database SHA256')
conn=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
counts=collections.Counter()
with open(sys.argv[3],"w") as w:
 for l in open(sys.argv[2]):
  q=json.loads(l); lang=q['language']; word=q['reference'].split('\t')[0]
  r=conn.execute('select payload from spelling where language=? and word=?',(lang,word)).fetchone()
  d=json.loads(r[0]) if r else None
  state='unknown' if not d else 'bounded_prior_spelling' if d['F_spelling_bound'][1]<100 else 'unbounded_prior_spelling'
  counts[(lang,state)]+=1
  print(json.dumps({'family':q['family'],'census_key':q['census_key'],'source':q['slot']['source'],'reference':q['reference'],'language':lang,'state':state,'spelling_F_upper':None if not d else d['F_spelling_bound'][1],'IPM_F_P_written':False},ensure_ascii=False,sort_keys=True,separators=(',',':')),file=w)
print(json.dumps({f'{a}:{b}':v for (a,b),v in sorted(counts.items())}))
print(digest)
