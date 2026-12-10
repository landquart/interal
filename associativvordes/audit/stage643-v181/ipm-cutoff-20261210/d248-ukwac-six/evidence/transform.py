"""Audit plausible published orthographic cleaner variants, no frequency assignment."""
import collections,hashlib,json,re,sys,unicodedata
from pathlib import Path
from read_public_7z import member_bytes
src,cl=map(Path,sys.argv[1:]); raw=cl.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
DN=1774340186
wanted={k:round(v*DN/1000000) for z in json.loads(raw).values() for k,v in z.items()}
first=dict(list(wanted.items())[:30]); q=[q for q in first if q.isalpha()]
ends=re.compile(r"^[^\w]+|[^\w]+$")
inter=re.compile(r"[^a-z]+")
std=str.maketrans('—–−‘’ʼ`','---\'\'\'\'')
steps=('case','strip','edge','nfc','nfkc','ascii_edge','all_letter','trans','trim_digits')
counts={p:collections.Counter() for p in steps}; d=collections.defaultdict(list); totals=collections.Counter()
def add(p,s,c):
 if s in wanted:counts[p][s]+=c
 if s and s[0].isalpha() and all(z.isalpha() or z in "-'" for z in s):totals[p]+=c
H=hashlib.sha256();tail=b''
for chunk in member_bytes(src):
 H.update(chunk); ls=(tail+chunk).split(b'\n');tail=ls.pop()
 for line in ls:
  a,w=line.removesuffix(b'\r').split(b'\t',1);c=int(a)
  try:s=w.decode('utf8')
  except UnicodeDecodeError:s=w.decode('latin1')
  z=s.casefold(); st=z.strip(); w2=ends.sub('',st); nx=unicodedata.normalize('NFKC',st)
  ax=unicodedata.normalize('NFKD',nx).encode('ascii','ignore').decode('ascii')
  lts=inter.sub('',ax)
  if lts in q and st!=lts and c>=5:d[lts].append([s,c])
  variants=(z,st,w2,unicodedata.normalize('NFC',st),nx,ends.sub('',ax),lts,ends.sub('',nx.translate(std)),w2.strip('0123456789_'))
  if len(set(variants))==1:
   if z in wanted:
    for p in steps:counts[p][z]+=c
  else:
   for p,v in zip(steps,variants):
    if v in wanted:counts[p][v]+=c
assert not tail and H.hexdigest()=='fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'
out={p:{'full_exact_matches':sum(c[k]==v for k,v in wanted.items()),'high_controls':[(k,v,c[k]) for k,v in first.items()], 'approved_smaller':sum(v<c[k] for k,v in wanted.items()),'approved_larger':sum(v>c[k] for k,v in wanted.items())} for p,c in counts.items()}
print(json.dumps({'diagnostics':out,'frequent_spelling_contributors':dict(d),'write_count':0},ensure_ascii=False,indent=2,sort_keys=True))
