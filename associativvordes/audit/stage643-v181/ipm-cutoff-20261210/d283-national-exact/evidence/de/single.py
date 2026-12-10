"""Reproduce the only required ordinary typed source slot from frozen DE edition."""
import sys,json,gzip,hashlib
from pathlib import Path
src=Path(sys.argv[1])
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
with gzip.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  if i!=78008:continue
  x=json.loads(b);assert x.get('word')=='Partizipialkonstruktion' and x.get('pos')=='noun'
  print(json.dumps([{k:x.get(k) for k in ('word','pos','etymology_text','forms','senses','etymology_templates')}|dict(line=i,sha256=hashlib.sha256(b.rstrip(b'\n')).hexdigest())],ensure_ascii=False,sort_keys=True,indent=2))
  break
