import gzip,hashlib,sys,json
from pathlib import Path
src=Path(sys.argv[1])
p='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==p
w={107588,442867};rows={}
with gzip.open(src,'rb') as f:
 for i,r in enumerate(f,1):
  if i not in w:continue
  rows[str(i)]=r.decode('utf-8')
  if len(rows)==len(w):break
assert set(rows)=={str(i) for i in w}
print(json.dumps(dict(source_sha=p,raw=rows),ensure_ascii=False,sort_keys=True,indent=2))
