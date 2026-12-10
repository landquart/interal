"""One reproducible native mass pass for an exact, case-insensitive spelling envelope."""
import collections,gzip,hashlib,json,lzma,re,sys,unicodedata
from pathlib import Path
from read_public_7z import member_bytes
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
targets=('expositional','reinvention','projectionist')
shell=lambda names:{t for t in targets if any(t in w for w in names)}
parts={'re':{'re'},'invention':{'invention','inventions'},'ex':{'ex'},'positional':{'positional'},'pro':{'pro'},'jectionist':{'jectionist','jectionists'}}
if sys.argv[1]=='bnc':
 a,b=map(Path,sys.argv[2:])
 raw=sha(a);lk=sha(b)
 assert raw=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and lk=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
 look=json.load(gzip.open(b,'rt'));tot={t:collections.Counter() for t in targets}; bins={x:collections.Counter() for x in parts}
 last=None;total_mass=0
 with lzma.open(a,'rt') as f:
  for i,s in enumerate(f,1):
   w,count,k=s.split(); c=int(count);total_mass+=c
   if w!=last:
    ws={n(w),n(look.get(w,w))}; t=shell(ws); ps={x for x,v in parts.items() if ws&v}; last=w
   for x in t:tot[x][w]+=c
   for x in ps:bins[x][int(k)]+=c
 assert i==13183627
 splits={}
 for x,y in [('re','invention'),('ex','positional'),('pro','jectionist')]:
  s=[[k,bins[x][k],bins[y][k]] for k in sorted(bins[x].keys() & bins[y].keys())]
  splits[x+' '+y]={'cooccurrence_bins':s,'overinclusive_upper_tokens':sum(min(z[1:]) for z in s)}
 o=dict(raw_sha=raw,lookup_sha=lk,raw_rows=i,raw_full_token_mass=total_mass,denominator_existing_proof=95796123,wordforms=tot,split_upper=splits)
else:
 a=Path(sys.argv[2]);raw=sha(a);assert raw=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
 H=hashlib.sha256();tail=b'';i=cnt=0;tot={t:[] for t in targets};pc={x:0 for x in parts}
 for ch in member_bytes(a):
  H.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
  for line in lines:
   p,w=line.removesuffix(b'\r').split(b'\t',1);i+=1;k=int(p);cnt+=k
   lo=w.lower()
   w0=w.decode('latin1')
   try:w1=w.decode('utf8')
   except UnicodeDecodeError:
    try:w1=w.decode('cp1252')
    except UnicodeDecodeError:w1=w0
   norms={n(w0),n(w1)}
   for t in shell(norms):tot[t].append([i,w0,k,hashlib.sha256(line+b'\n').hexdigest()])
   for x,v in parts.items():
    if norms&v:pc[x]+=k
 assert not tail and (H.hexdigest(),i,cnt)==('fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',10938989,2128165157)
 o=dict(raw_sha=raw,decompressed_sha=H.hexdigest(),rows=i,total_mass=cnt,wordforms=tot,split_constituent_counts=pc)
print(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2))
