"""One national lexical query per target, one etymological query per donor, one frequency query per word/list.
Input targets come only from the two independent generated pools; NO reference list or gold family is read.
"""
from r22_bound_dictionary import load_lexical
import collections,json,gzip,pathlib,sys,hashlib,time,unicodedata
def pack(x):return gzip.compress(json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode(),mtime=0)
def key(l,w):return hashlib.sha256((l+'\0'+unicodedata.normalize('NFC',w).lower()).encode()).hexdigest()[:20]
def run(p1,p2,et,links,out):
 s=time.monotonic();g1=json.loads(gzip.decompress(pathlib.Path(p1).read_bytes()));g2=json.loads(gzip.decompress(pathlib.Path(p2).read_bytes()));targets={r[0] for r in g1['named']}|{r[0] for r in g1['reverse']}|{t for r in g2['retained_priority'] for t in r[4]}
 _,_,W=load_lexical();groups=collections.defaultdict(lambda:collections.defaultdict(set));langwords=collections.defaultdict(set)
 for l,db in W.items():
  for (w,pos),ids in db.items():
   if ' ' in w or not w:continue
   for t in ids&targets:
    j=key(l,w);groups[t][l].add(j);langwords[l].add(w)
 del W;print('national',len(targets),sum(len(ws) for ws in langwords.values()),round(time.monotonic()-s,3),flush=True)
 donors={r[1] for r in g1['named']}|{r[0] for r in g2['retained_priority']};names={}
 for line in open(et):
  a=line.rstrip('\n').split('\t',4)
  if len(a)>3 and a[1] in ('en','fr','it','de','es','ru') and a[3] and len(a[3].strip().split())==1:
   w=a[3].strip()
   if w[0].isalpha() and w[-1].isalpha():names[int(a[0])]=(a[1],key(a[1],w))
 edges=collections.defaultdict(list);valid={'inh','bor','der','der(p)','der(s)','cmpd+bor'}
 for j,row in enumerate(open(links),1):
  typ,ch,par=row.split('\t');k,i=int(par),int(ch)
  if typ in valid and k>0 and i!=k:edges[k].append((i,j))
 descendant={}
 for i in sorted(donors):
  seen={i};front=[i];outcomes=set()
  if i in names:outcomes.add(names[i])
  for d in range(3): # candidate retrieval budget only; no missing edge can reject a family
   nxt=[]
   for n in front:
    for child,j in edges.get(n,()):
     if child in seen:continue
     seen.add(child);nxt.append(child)
     if child in names:outcomes.add(names[child])
   front=nxt
  descendant[i]=sorted(outcomes)
 by={t:{l:sorted(v) for l,v in L.items()} for t,L in groups.items()};pathlib.Path(out+'-shared.local.gz').write_bytes(pack(dict(targets=by,descendants=descendant)));pathlib.Path(out+'-national-headwords.PRIVATE.gz').write_bytes(pack({l:sorted(v) for l,v in langwords.items()}));print('donor/targets',len(donors),len(groups),round(time.monotonic()-s,3),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
