"""One exact BNC grouped upper for optional fallible split of four attested altercate forms."""
import collections,gzip,hashlib,json,lzma,sys,unicodedata
from pathlib import Path
src,lookup=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw=dh(src); lp=dh(lookup)
assert raw=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and lp=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt'))
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
L={'alter'}
R={'cate','cates','cated','cating'}
last=None; ag=collections.Counter();bg=collections.Counter(); hits={}
# The checked lexical token halves can include hyphen, formatting, case, and lookup variants, but not unrelated 'alternative / category' prefixes.
with lzma.open(src,'rt') as f:
 for i,line in enumerate(f,1):
  w,v,grp=line.split()
  if w!=last:
   s={n(w),n(look.get(w,w))}; a=bool(s&L); b=bool(s&R);last=w
  if a or b:
   v=int(v);g=int(grp)
   if a:ag[g]+=v
   if b:bg[g]+=v
   hits[w]=hits.get(w,0)+v
assert i==13183627
g=[[k,ag[k],bg[k]] for k in sorted(ag.keys()&bg.keys())]
print(json.dumps(dict(source_sha256=raw,lookup_sha256=lp,source_rows=i,left=sorted(L),right=sorted(R),literal_or_lookup_counts=hits,
 grouped_receipt=g,aggregated_min_upper=sum(min(j[1:]) for j in g),spelling_only_upper=True,source_point=False),ensure_ascii=False,sort_keys=True,indent=2))
