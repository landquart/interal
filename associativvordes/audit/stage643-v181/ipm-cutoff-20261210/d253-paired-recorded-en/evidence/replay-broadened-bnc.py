"""One exact BNC pass to measure safe coarser guards for a restricted diagnostic set."""
from pathlib import Path
import collections,lzma,gzip,sys,json,unicodedata,hashlib
a,b=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(a)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert dh(b)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(b,'rt'))
W={
 'disimpede':('impede','dis','impede'),
 'impeder':('impede','impede','er'),
 'overstringent':('stringent','over','stringent'),
 'understringent':('stringent','under','stringent'),
 'carnalize':('carnal','carnal','ize'),
 'carnalness':('carnal','carnal','ness'),
 'vivaciously':('vivacious','vivacious','ly'),
 'vivaciousness':('vivacious','vivacious','ness'),
 'impugnation':('impugn','impugn','ation'),
 'impugner':('impugn','impugn','er'),
}

def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
tot=collections.defaultdict(collections.Counter)
p=collections.defaultdict(collections.Counter); words=sorted({y for x in W.values() for y in x}|{'ization','sequel','sequelization','sequelisation'})
for w in words:tot[w]
last=None;n0=0
with lzma.open(a,'rt') as f:
 for i,line in enumerate(f,1):
  w,c,lg=line.split()
  if w!=last:
   pair={n(w),n(look.get(w,w))}
   raw={term for term in words if any(term in x for x in pair)}
   split={term for term in words if any(x.startswith(term) for x in pair)}
   last=w
  for term in raw:tot[term][w]+=int(c)
  for term in split:p[term][int(lg)]+=int(c)
assert i==13183627
o={}
for w,(s,st,end) in W.items():
 x=p[st]; y=(p[end]+p['ization']) if w=='sequelization' else p[end]
 z=[[k,x[k],y[k]] for k in sorted(x.keys()&y.keys())]
 o[w]=dict(spellings={k:s for k,s in sorted(tot[s].items())},raw_shell_count=sum(tot[s].values()),split_constituents=[st,end],
    cooccurrence_bins=z,cooccurrence_upper_token_count=sum(min(row[1:]) for row in z),maximum_character_shell_only=s,replay_reason='strictly overinclusive potential nearby lexemes and document-length bin counts; no source point')
print(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2))
