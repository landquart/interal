"""Reproduce the corpus part of evidence/nano.json from exact original source."""
import json,gzip,hashlib,lzma,sys,collections
from pathlib import Path
src,lookup=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
expected=json.loads(Path(__file__).with_name('nano.json').read_text())
assert dh(src)==expected['archive_sha256'] and dh(lookup)==expected['lookup_sha256']
look=json.load(gzip.open(lookup,'rt')); bins=collections.defaultdict(collections.Counter)
def n(w):return ''.join(ch for ch in w.casefold() if ch.isalpha())
parts=('nano','indentation','nanoindentation')
direct=collections.Counter();last=None
with lzma.open(src,'rt') as f:
 for j,l in enumerate(f,1):
  w,v,lg=l.split()
  if w!=last:
   pair={n(w),n(look.get(w,w))}
   ks={p for p in parts if any(s.startswith(p) for s in pair)}
   last=w
  for p in ks:bins[p][int(lg)]+=int(v)
  if 'nanoindentation' in ks:direct[w]+=int(v)
assert j==expected['rows'] and dict(direct)==expected['direct']
a,b=(bins[p] for p in parts[:2]); overlap=[[k,a[k],b[k]] for k in sorted(a.keys()&b.keys())]
assert overlap==expected['length_overlap'] and [sum(v.values()) for v in (a,b)]==expected['part_totals']
print('pinned original ledger, match of all bins and totals')
