import sys,json,collections,lzma,gzip,hashlib,unicodedata,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_public_7z import member_bytes
a,b,u=map(Path,sys.argv[1:]);pins={a:'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',b:'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',u:'d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'}
for p,x in pins.items():
 with p.open('rb') as q:assert hashlib.file_digest(q,'sha256').hexdigest()==x
K={'istic','dependently','dependent','interdependent','independently','cled','ocled','cleds','mono','monocle','monocles','monocled'}
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
look=json.load(gzip.open(b,'rt'));B=collections.defaultdict(collections.Counter); w0=None
with lzma.open(a,'rt') as f:
 for i,line in enumerate(f,1):
  w,c,doc=line.split()
  if w!=w0:
   hit={n(w),n(look.get(w,w))}&K;w0=w
  for k in hit:B[k][w]+=int(c)
assert i==13183627
q=collections.defaultdict(list);h=hashlib.sha256();tail=b'';i=m=0
KB={k.encode('ascii') for k in K}; strip=re.compile(rb'[^a-z]')
for ch in member_bytes(u):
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
  if hits:
   for k in hits:q[k].append([i,w.decode('latin1'),c,hashlib.sha256(line+b'\n').hexdigest()])
assert (not tail,i,m,h.hexdigest())==(True,10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
print(json.dumps(dict(bnc=B,web=q,source_hashes=[*list(pins.values())],raw_lookup={x:look.get(x) for x in sorted(K)}),indent=2,sort_keys=True,ensure_ascii=False))
