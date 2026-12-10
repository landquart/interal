"""One selective scan of the independently fingerprinted German original corpus."""
import collections,hashlib,json,re,sys,tarfile,unicodedata
from pathlib import Path
src,adj=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(src)=='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505'
assert dh(adj)=='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
rx={k:re.compile(v) for k,v in {'deregulieren':'deregu[l]?ier','manieriert':'manier','Frakturschrift':'fraktur.?schrift'}.items()}
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if ch.isascii() and ch.isalpha())
h=hashlib.sha256();r=collections.defaultdict(list);p=collections.defaultdict(list)
with tarfile.open(src,'r|gz') as f:
 for m in f:
  if m.name!='deu_mixed-typical_2011_1M/deu_mixed-typical_2011_1M-words.txt':continue
  for i,b in enumerate(f.extractfile(m),1):
   h.update(b);rid,w,v=b.decode().rstrip('\n').split('\t');k=n(w)
   for label,x in rx.items():
    if x.search(k):r[label].append([int(rid),w,int(v),hashlib.sha256(b).hexdigest()])
  break
assert i==510064 and h.hexdigest()=='b3f172d9ce14752852e0eaefa4c472efe73a710725c0a9bac7ad7073cf22cb3c'
for rank,c in json.loads(adj.read_bytes()).items():
 for w,v in c.items():
  for label,x in rx.items():
   if x.search(n(w)):p[label].append([int(rank),w,v])
out={}
for l in rx:
 out[l]=dict(native=r[l],approved=p[l],native_count=sum(x[2] for x in r[l]),literal_native_count=sum(x[2] for x in r[l] if x[1].casefold()==l.casefold()),approved_mass=sum(x[2] for x in p[l]),no_frequency_changes=True,source_transform_unknown=True)
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
