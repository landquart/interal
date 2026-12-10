import collections,gzip,hashlib,json,lzma,re,sys
from pathlib import Path
src,lookup=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(src)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert dh(lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt'))
queries={'wikiproject':('wiki','project'),'deproject':('de','project'),'retroject':('retro','ject'),
'nondemented':('non','demented'),'pseudodementia':('pseudo','dementia'),'bronchoprovocation':('broncho','provocation'),
'dissolutionism':('dissolution','ism'),'undissolve':('un','dissolve'),'nonprosecution':('non','prosecution'),'reprosecution':('re','prosecution')}
for q in 'derisiveness inscribable remembrancer admirate indignify indignatio indign prevalency'.split():queries[q]=(q,)
parts=sorted(set(queries)|{r for v in queries.values() for r in v});pat=re.compile('|'.join(parts))
pool=collections.defaultdict(collections.Counter);direct=collections.defaultdict(collections.Counter)
def norm(w): return ''.join(x for x in w.casefold() if x.isalpha())
last=None
with lzma.open(src,'rt') as f:
 for n,l in enumerate(f,1):
  w,v,lg=l.split()
  if w!=last:
   pair={norm(w),norm(look.get(w,w))}
   ks={p for p in parts if any(s.startswith(p) for s in pair)} if any(pat.search(s) for s in pair) else set()
   last=w
  if not ks:continue
  for p in ks:
   pool[p][int(lg)]+=int(v)
   if p in queries:direct[p][w]+=int(v)
assert n==13183627
o={}
for key,q in sorted(queries.items()):
 rows=[] if len(q)==1 else [[k,pool[q[0]][k],pool[q[1]][k]] for k in sorted(pool[q[0]].keys()&pool[q[1]].keys())]
 o[key]=dict(direct=dict(direct[key]),part_totals=[sum(pool[w].values()) for w in q],grouped_extra_upper=sum(min(z[1:]) for z in rows), length_overlap=rows)
print(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2))
