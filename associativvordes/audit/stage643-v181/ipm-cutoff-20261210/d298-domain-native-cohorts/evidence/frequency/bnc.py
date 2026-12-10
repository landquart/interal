from pathlib import Path
import collections,lzma,gzip,sys,json,unicodedata,hashlib,re
a,b=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw,lookup=dh(a),dh(b)
assert raw=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert lookup=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(b,'rt'))
W={'bistability': ('bistabilit','bi','stability'),'metastability':('metastabilit','meta','stability'),'photostabilize':('photostabili','photo','stabilize')}
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
tot=collections.defaultdict(collections.Counter)
p=collections.defaultdict(collections.Counter)
prefixes={'bi','meta','photo'}
patterns={w:re.compile(r'^'+w+r'$') for w in prefixes}
patterns.update(stability=re.compile(r'^stabilit(?:y|ies)$'),stabilize=re.compile(r'^stabili[sz](?:e|es|ed|ing)$'))
shell=re.compile('|'.join(x[0] for x in W.values()))
last=None
with lzma.open(a,'rt') as f:
 for i,line in enumerate(f,1):
  w,c,lg=line.split()
  if w!=last:
   pair={n(w),n(look.get(w,w))}
   xrow={term for term,pp in patterns.items() if any(pp.search(x) for x in pair)}
   rrow={term for term,x in W.items() if any(x[0] in f for f in pair)} if any(shell.search(x) for x in pair) else set()
   last=w
  for term in rrow:tot[term][w]+=int(c)
  for term in xrow:p[term][int(lg)]+=int(c)
assert i==13183627
o={}
for w,(s,st,end) in W.items():
 x=p[st]; y=p[end]
 z=[[k,x[k],y[k]] for k in sorted(x.keys()&y.keys())]
 o[w]=dict(spellings={k:s for k,s in sorted(tot[w].items())},raw_shell_count=sum(tot[w].values()),split_constituents=[st,end],
    cooccurrence_bins=z,cooccurrence_upper_token_count=sum(min(row[1:]) for row in z),maximum_character_shell_only=s,replay_reason='strictly overinclusive possible wordforms and document-length pairs without adjacency; no point')
print(json.dumps(dict(raw_SHA=raw,lookup_SHA=lookup,raw_rows=i,denominator=95796123,targets=o),ensure_ascii=False,sort_keys=True,indent=2))
