"""One exact BNC pass: do not count a raw row twice when its lookup is another compatible form."""
import collections,gzip,hashlib,json,lzma,sys,unicodedata
from pathlib import Path
src,lookup=map(Path,sys.argv[1:])
def dh(s):
 with s.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw_digest=dh(src);lookup_digest=dh(lookup)
assert raw_digest=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and lookup_digest=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt'))
def n(w):return ''.join(ch for ch in unicodedata.normalize("NFKD",w.casefold()) if 'a'<=ch<='z')
targets={'undissolve':(['un'],['dissolve','dissolves','dissolved','dissolving'],'undissolv'),
         'dissolutionism':(['dissolution','dissolutions'],['ism','isms','ist','ists'],'dissolutionis')}
cc={w:[collections.Counter(),collections.Counter(),collections.Counter()] for w in targets}
v0=None
with lzma.open(src,'rt') as f:
 for i,line in enumerate(f,1):
  w,c,lg=line.split()
  if w!=v0:
   p={n(w),n(look.get(w,w))};v0=w
   j={k:(bool(p.intersection(x)),bool(p.intersection(y)),any(z in a for a in p)) for k,(x,y,z) in targets.items()}
  i0=int(lg);c0=int(c)
  for k,(x,y,z) in j.items():
   P,Q,R=cc[k]
   if x:P[i0]+=c0
   if y:Q[i0]+=c0
   if z:R[w]+=c0
assert i==13183627
print(json.dumps({k:dict(spellings=sorted(R.items()),raw_shell=sum(R.values()),split=sum(min(P[g],Q[g]) for g in P.keys()&Q.keys()),bins=[[g,P[g],Q[g]] for g in sorted(P.keys()&Q.keys())],normalized_cohorts=targets[k],archive_sha256=raw_digest,lookup_sha256=lookup_digest) for k,(P,Q,R) in cc.items()},sort_keys=True,indent=2))
