import gzip,hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
w={'definability','definement','definitionless','definitiveness','definable','definitive','definitional','define','definitive­ness','definition-less','definition less'}
out=[]
with gzip.open(p,'rb') as f:
 for n,line in enumerate(f,1):
  if not any(k.encode() in line for k in w):continue
  x=json.loads(line)
  if x.get('word') not in w or x.get('lang_code')!='en':continue
  out.append({k:x.get(k) for k in ('word','pos','etymology_text','forms','senses')}|dict(line=n,sha256=hashlib.sha256(line.rstrip(b'\n')).hexdigest()))
assert n==1499161
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
