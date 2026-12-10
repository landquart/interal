"""Read-only preflight: count conservative candidate neighbourhoods in original pinned BNC document forms."""
import collections,hashlib,json,lzma,re,sys,unicodedata
from pathlib import Path
src=Path(sys.argv[1])
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
groups=json.loads(Path(sys.argv[2]).read_text())
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalpha())
ss={norm(a['candidate'].split('\t')[0]) for x in groups for a in x['possible'] if ' ' not in a['candidate'].split('\t')[0]}
variants={
 'resembler':['resembl','rezembl'],
 'assimilatory':['assimilator','assymilator'],
 'unsolvable':['unsolvabl','unsolveabl'],
 'nonvocational':['nonvocationa'],
 'prevocational':['prevocationa'],
 'preformation':['preformation','praeformation'],
 'sequela':['sequel[aeæ]'],
 'veritas':['verita[st]'],
 'vocationalist':['vocationalist'],
}
pats={w:re.compile('|'.join(variants.get(w,[re.escape(w)]))) for w in sorted(ss)}
hits={w:collections.Counter() for w in pats}
ntypes=cnt=0;prev=None
with lzma.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  typ,n,d=b.split();n,d=int(n),int(d);cnt+=n
  if typ!=prev:
   assert prev is None or prev<typ
   w=typ.decode();s=norm(w)
   keys=[k for k,p in pats.items() if p.search(s)]
   ntypes+=1;prev=typ
  for k in keys:hits[k][w]+=n
assert (i,ntypes,cnt)==(13183627,363828,104778375)
a={k:dict(exact=sum(v for w,v in d.items() if norm(w)==k),sum=sum(d.values()),wordforms=dict(d),pattern=pats[k].pattern) for k,d in hits.items()}
print(json.dumps(a,ensure_ascii=False,indent=2,sort_keys=True))
