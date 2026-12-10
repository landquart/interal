import gzip,hashlib,json,re,sys
from pathlib import Path
src=Path(sys.argv[1])
pats={'counter-intention','counterintention','labor-intensiveness','labour-intensiveness','work-intensive','cross-attention','meta-attention','contributorily','noncontributory','postrevolutionary','prerevolutionary','pseudorevolutionary','ultrarevolutionary','attractivity'}
r=re.compile(b'"word" *: *"(?:'+b'|'.join(t.encode() for t in sorted(pats))+b')"')
out=[]
with gzip.open(src,'rb') as f:
 for n,line in enumerate(f,1):
  if not r.search(line):continue
  x=json.loads(line)
  if x.get('word') not in pats or x.get('lang_code')!='en':continue
  out.append({k:x.get(k) for k in ('word','pos','etymology_text','forms','senses')}|dict(line=n,sha256=hashlib.sha256(line.rstrip(b'\n')).hexdigest()))
assert n==1499161,n
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
