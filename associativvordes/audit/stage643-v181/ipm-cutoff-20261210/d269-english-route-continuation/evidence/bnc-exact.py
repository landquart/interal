"""One exact BNC pass to measure safe coarser guards for a restricted diagnostic set."""
from pathlib import Path
import collections,lzma,gzip,sys,json,unicodedata,hashlib
a,b=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(a)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert dh(b)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(b,'rt'))
shell={'aberrational','microaberrat'}
parts={'micro','aberration','aberrations','al'}
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
tot=collections.defaultdict(collections.Counter)
p=collections.defaultdict(collections.Counter); words=sorted(shell|parts)
for w in words:tot[w]
last=None;n0=0
with lzma.open(a,'rt') as f:
 for i,line in enumerate(f,1):
  w,c,lg=line.split()
  if w!=last:
   pair={n(w),n(look.get(w,w))}
   raw={term for term in words if any(term in x for x in pair)}
   split={term for term in words if term==n(w)}
   last=w
  for term in raw:tot[term][w]+=int(c)
  for term in split:p[term][int(lg)]+=int(c)
assert i==13183627

schemes={'aberrational':[['aberration'],['al']], 'microaberration':[['micro'],['aberration','aberrations']]}
o={}
for w,groups in schemes.items():
 counters=[sum((p[x] for x in g),collections.Counter()) for g in groups]
 bins=sorted(set.intersection(*(set(k) for k in counters)))
 states=[[k]+[c[k] for c in counters] for k in bins]
 o[w]=dict(bin_rows=states,count=sum(min(a[1:]) for a in states))
assert len(tot)==len(words)
print(json.dumps(dict(splits=o,raw_rows={w:dict(tot[w]) for w in sorted(shell)}),ensure_ascii=False,sort_keys=True,indent=2))
