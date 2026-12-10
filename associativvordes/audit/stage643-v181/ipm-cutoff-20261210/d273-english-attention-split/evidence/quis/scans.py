"""Both frozen English sources, all possible single joins, one pass each."""
import collections,re,json,hashlib,sys,unicodedata,gzip,lzma
from pathlib import Path
src,adj,mode=sys.argv[1:];src,adj=map(Path,(src,adj));
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(w): return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
targets=('acquirability','acquirabilities','acquirable','acquirables','acquiry','acquiries','unacquire','unacquires','unacquired','unacquiring','inquiree','inquirees','enquiree','enquirees','inquirist','inquirists','enquirist','enquirists','inquisitional','acquisitional','reacquisition','reacquisitions','inquisitee','inquisitees','inquisitively')
q=[[(x[:i],x[i:]) for i in range(1,len(x))] for x in targets]
wanted=set(targets)|{w for a in q for k in a for w in k}
r=collections.defaultdict(collections.Counter);p=collections.defaultdict(collections.Counter);h=hashlib.sha256();mass=N=0
if mode=='bnc':
 assert sha(src)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040' and sha(adj)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
 look=json.load(gzip.open(adj,'rt'));l=None
 with lzma.open(src,'rt') as f:
  for row in f:
   N+=1; w,c,g=row.split()
   if w!=l:
    s={norm(w),norm(look.get(w,w))}; found=s&wanted
    full={k for k in targets if any(k in a for a in s)}
    l=w
   if found or full:
    c=int(c);g=int(g)
    for k in found:p[k][g]+=c
    for k in full:r[k][w]+=c
 assert N==13183627
 out={}
 for target,splits in zip(targets,q):
  Q=[]
  for a,b in splits:
   x,y=p[a],p[b]; z=[(k,x[k],y[k]) for k in sorted(x.keys()&y.keys())]
   Q.append([a,b,sum(min(l,m) for _,l,m in z),z])
  out[target]={'joins':Q,'joined':r[target]}
else:
 sys.path.insert(0,str(Path(__file__).resolve().parents[2]));from read_public_7z import member_bytes
 assert sha(src)=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4' and sha(adj)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
 a0={x.encode():x for x in wanted}; letter=re.compile(rb'[^a-z]');tail=b'';raw=collections.Counter();approved=collections.Counter();fullr=collections.defaultdict(list);fullp=collections.defaultdict(list)
 kt=[(x.encode(),x) for x in targets]
 for chunk in member_bytes(src):
  h.update(chunk);zs=(tail+chunk).split(b'\n');tail=zs.pop()
  for row in zs:
   a,w=row.removesuffix(b'\r').split(b'\t',1);N+=1;c=int(a);mass+=c
   if w.isascii():
    k=letter.sub(b'',w.lower());found={a0[k]} if k in a0 else set();full={s for b,s in kt if b in k}
   else:
    s=w.decode('latin1')
    try:t=w.decode('utf8')
    except UnicodeDecodeError:
     try:t=w.decode('cp1252')
     except UnicodeDecodeError:t=s
    z={norm(s),norm(t)};found=z&wanted;full={s for s in targets if any(s in k for k in z)}
   for s in found:raw[s]+=c
   for s in full:fullr[s].append([N,w.decode('latin1'),c,hashlib.sha256(row+b'\n').hexdigest()])
 assert (not tail,N,mass,h.hexdigest())==(True,10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
 for j,z in json.load(open(adj)).items():
  (w,ip),=z.items();k=norm(w);c=round(ip*1774340186/1000000)
  if k in wanted:approved[k]+=c
  for x in targets:
   if x in k:fullp[x].append([j,w,c,ip])
 out={t:{'joins':[[a,b,raw[a],raw[b],approved[a],approved[b]] for a,b in splits],'joined_raw':fullr[t],'joined_approved':fullp[t]} for t,splits in zip(targets,q)}
print(json.dumps({'mode':mode,'rows':N,'mass':mass,'targets':out},sort_keys=True,indent=2,ensure_ascii=False))
