"""One full pass over original BNC document wordforms for the exact impact shortlist."""
import collections,hashlib,json,lzma,re,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
RAW='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
DEN=95796123
SPECS={
 'ferruginously':r'ferr[ou]g[iy]ne?ousl[yi]',
 'hereditarily':r'h[ae]r[ei]d[ei]tar[iy]l[yi]',
 'risibility':r'r[iy]s[iy]b[iye]l[iy]t',
 'simulated':r's[iy]m[ou]lat',
 'contactless':r'c[oau]nta[ck]tless',
 'abstinent':r'abst[iy]nen[td]',
 'veracious':r'v[ea]r[ae][ct]ious',
}
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalpha())
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw,out=map(Path,sys.argv[1:])
assert sha(raw)==RAW
pats={w:re.compile(q) for w,q in SPECS.items()}
prev=None;ntypes=cnt=0;words={w:collections.Counter() for w in SPECS}; loci={w:[] for w in SPECS}
with lzma.open(raw,'rb') as f:
 for i,b in enumerate(f,1):
  typ,n,d=b.split();n,d=int(n),int(d);cnt+=n
  if typ!=prev:
   assert prev is None or prev<typ
   w=typ.decode();s=norm(w)
   keys=[k for k,p in pats.items() if p.search(s)]
   ntypes+=1;prev=typ
  for k in keys:
   words[k][w]+=n;loci[k].append([i,w,n,d])
assert (i,ntypes,cnt)==(13183627,363828,104778375)
data={}
for k,m in words.items():
 n=sum(m.values())
 ub=str((D(n)*D(10**6)/D(DEN)).quantize(D('0.000001'),rounding=ROUND_CEILING))
 data[k]=dict(row_loci=loci[k],wordforms=dict(m),count=n,ceiling_IPM=ub,
              has_positive_exact_head=any(norm(w)==k and v>0 for w,v in m.items()),pattern=SPECS[k])
out.write_text(json.dumps(dict(digest=RAW,rows=i,types=ntypes,total=cnt,legacy_denominator=DEN,results=data),ensure_ascii=False,indent=2,sort_keys=True)+'\n')
