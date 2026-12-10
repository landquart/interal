import collections,lzma,re,json,gzip,hashlib,sys
from pathlib import Path
src,lookup=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(src)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and dh(lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt')); patterns={s:re.compile(s) for s in ('attractab','attractivit','definabilit','definement','definitiveness')}
cnt={s:collections.Counter() for s in patterns}
last='';hits=[];N=0
with lzma.open(src,'rt') as f:
 for n,l in enumerate(f,1):
  w,v,_=l.split()
  if w!=last:
   orig=w.casefold().replace('-','');other=look.get(w,w).casefold().replace('-','');hits=[k for k,p in patterns.items() if p.search(orig) or p.search(other)];last=w
  for k in hits:cnt[k][w]+=int(v)
assert n==13183627
print(json.dumps(cnt,sort_keys=True,ensure_ascii=False,indent=2))
