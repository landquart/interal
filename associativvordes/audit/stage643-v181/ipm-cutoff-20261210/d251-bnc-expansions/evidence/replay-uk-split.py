"""Charge every compatible isolated tail or prefix to overbound hypothetical split forms."""
import sys,json,collections,hashlib,unicodedata,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_public_7z import member_bytes
a,ap=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(a)=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
assert dh(ap)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
K={'radio','purity','ferro','magnetically','zygously','hetero','doxist','heterodox','ist','sequel','ization','isation','ness','erroneous'}
KB={k.encode('ascii') for k in K};strip=re.compile(rb'[^a-z]')
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
q=collections.defaultdict(list);h=hashlib.sha256();tail=b'';i=m=0
for ch in member_bytes(a):
 h.update(ch);l=(tail+ch).split(b'\n');tail=l.pop()
 for line in l:
  a,w=line.removesuffix(b'\r').split(b'\t',1);i+=1;c=int(a);m+=c
  if w.isascii():
   b=strip.sub(b'',w.lower()); hits={b.decode('ascii')} if b in KB else set()
  else:
   s=w.decode('latin1')
   try:t=w.decode('utf8')
   except UnicodeDecodeError:
    try:t=w.decode('cp1252')
    except UnicodeDecodeError:t=s
   hits={n(s),n(t)}&K
  for k in hits:q[k].append([i,w.decode('latin1'),c,hashlib.sha256(line+b'\n').hexdigest()])
assert (not tail,i,m,h.hexdigest())==(True,10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
clean=collections.defaultdict(list)
for z in json.loads(ap.read_bytes()).values():
 for w,v in z.items():
  if (f:=n(w)) in K:clean[f].append([w,v])
print(json.dumps({k:{'raw':q[k],'approved':clean[k],'raw_count':sum(x[2] for x in q[k]),'approved_ipm_sum':sum(v for _,v in clean[k])} for k in sorted(K)},sort_keys=True,ensure_ascii=False,indent=2))
