"""One-pass diagnostic token envelopes for the exact remainder's known spelling inventories."""
import argparse,collections,gzip,hashlib,json,lzma,re,sys,unicodedata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_public_7z import member_bytes
def h(b):return hashlib.sha256(b).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
p=argparse.ArgumentParser()
for k in ('heads','bnc','lookup','uk','approved-bnc','approved-uk'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
q=json.loads(a.heads.read_bytes());T=q['targets'];head=q['heads'];assert len(T)==q['count']
patterns={w:{n(w)} for w in T};refs=collections.defaultdict(list);pieces={}
for w in T:
 if ' ' in w or '-' in w:
  pieces[w]=tuple(n(v) for v in re.split(r'[- ]+',w) if v)
for r in head:
 ww=r['word'].casefold(); attached={w for _,e in r['incoming'] if (w:=e['word'].casefold()) in patterns}
 if ww in patterns:attached.add(ww)
 for w in sorted(attached):
  patterns[w].add(n(r['word']))
  refs[w].append([r['word'],r['pos'],r['line'],r['raw_sha']])
  for f in r['forms']:
   if 'form' in f and not (set(f.get('tags',[])) & {'romanization','IPA'}):patterns[w].add(n(f['form']))
idx=collections.defaultdict(set)
for w,px in patterns.items():
 for v in px:
  if v:idx[v].add(w)
# C++ Aho-Corasick preserves every overlapping normalized spelling match.
from ctypes import CDLL, c_void_p, c_char_p, c_int, c_uint64, POINTER
lib=CDLL(str(Path(__file__).with_name('aho.so')))
lib.new_ac.restype=c_void_p
lib.ac_add.argtypes=(c_void_p,c_char_p,c_int)
lib.ac_build.argtypes=(c_void_p,)
lib.ac_find.argtypes=(c_void_p,c_char_p,POINTER(c_uint64))
lib.ac_find.restype=None
aa=lib.new_ac(); words=sorted(T); ids={w:j for j,w in enumerate(words)}
assert len(words)<=512
for spelling, terms in sorted(idx.items()):
 for term in sorted(terms):assert lib.ac_add(aa,spelling.encode('ascii'),ids[term])==0
assert lib.ac_build(aa)==0
bits=(c_uint64*8)()
def matches(sp):
 lib.ac_find(aa,sp.encode('ascii'),bits)
 found=set()
 for block,b in enumerate(bits):
  while b:
   lb=b & -b; k=lb.bit_length()-1
   found.add(words[block*64+k]);b-=lb
 return found
assert sha(a.bnc)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert sha(a.lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
assert sha(a.uk)=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
look=json.load(gzip.open(a.lookup,'rt')); bn=collections.defaultdict(collections.Counter); pp=collections.defaultdict(collections.Counter)
pkeys={part for seq in pieces.values() for part in seq}
last=None
with lzma.open(a.bnc,'rt') as f:
 for i,line in enumerate(f,1):
  w,x,l=line.split()
  if w!=last:
   ss={n(w),n(look.get(w,w))}
   ks=set().union(*(matches(s) for s in ss))
   pair=pkeys&ss;last=w
  for k in ks:bn[k][w]+=int(x)
  for token in pair:pp[token][int(l)]+=int(x)
assert i==13183627
u=collections.defaultdict(list);H=hashlib.sha256();tail=b'';i=cnt=0
for ch in member_bytes(a.uk):
 H.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
 for line in lines:
  p,w=line.removesuffix(b'\r').split(b'\t',1);i+=1;k=int(p);cnt+=k
  w0=w.decode('latin1')
  try:w1=w.decode('utf8')
  except UnicodeDecodeError:
   try:w1=w.decode('cp1252')
   except UnicodeDecodeError:w1=w0
  for nm in set().union(*(matches(v) for v in {n(w0),n(w1)})):
   u[nm].append([i,w0,k,h(line+b'\n')])
assert not tail and (H.hexdigest(),i,cnt)==('fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',10938989,2128165157)
a0=collections.defaultdict(list);a1=collections.defaultdict(list)
for f,tag,o in [(getattr(a,'approved_bnc'),'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',a0),(getattr(a,'approved_uk'),'4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b',a1)]:
 data=f.read_bytes();assert h(data)==tag
 for pos,row in json.loads(data).items():
  for w,v in row.items():
   for tgt in matches(n(w)):o[tgt].append([pos,w,v])
out={}
for w in T:
 px=pieces.get(w)
 if not px:group=[]
 else:
  target=[pp[v] for v in px]
  group=[[j,[v[j] for v in target]] for j in sorted(set.intersection(*(set(t) for t in target)))]
 out[w]=dict(spellings=sorted(patterns[w]),native_head_rows=refs[w],bnc_raw=bn[w],uk_raw=u[w],
  bnc_split_grouped=[px,group],bnc_approved=a0[w],uk_approved=a1[w],not_a_frequency_assignment=True)
print(json.dumps(dict(words=out,sha256_heads=h(a.heads.read_bytes()),scope='diagnostic over-inclusive spelling evidence; selection requires reviewed exact scope and fully justified preimage'),ensure_ascii=False,sort_keys=True,indent=2))
