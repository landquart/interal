import json,pathlib,collections,re,unicodedata,functools
from r20_native_lexical import N
from r20_pilot import CASES
H=pathlib.Path(__file__).parent
T=json.load(open(H/'r18-target-lexemes-private.json'));D=json.load(open(H/'r19-named-donors.json'))
L=['en','de','fr','es','it','ru'];F=collections.defaultdict(set)
for k in ('ordinary','hybrid'):
 for r in D[k]:F[r['target_synset']].add((r['donor_language'],r['donor_form']))
S={f:s for f,s,_,_ in CASES};extra={}; 
for (f,l),(w,_,_,_) in N.items():extra[S[f],l]=w
MAP=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','e','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','','y','','e','yu','ya']))
def norm(w):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',''.join(MAP.get(c,c) for c in w.lower())))
@functools.lru_cache(maxsize=400000)
def dist(a,b):
 if a==b:return 0
 if abs(len(a)-len(b))>2:return 99
 p=list(range(len(b)+1))
 for c in a:
  q=[p[0]+1]
  for j,d in enumerate(b):q.append(min(q[-1]+1,p[j+1]+1,p[j]+(c!=d)))
  p=q
 return p[-1]
def values(s,l):
 ws=list(T[s].get(l,[]))
 if (s,l) in extra and extra[s,l] not in ws:ws.append(extra[s,l])
 return ws
def calc(s):
 vals={l:values(s,l) for l in L};best=[]
 for cand in sorted({norm(w) for ws in vals.values() for w in ws if len(w)<=32 and not re.search(r'[ ,/]',w)}):
  if not cand:continue
  rows={}
  for l,ws in vals.items():
   ls=[]
   for ix,w in enumerate(ws):
    if re.search(r'[ ,/]',w):continue
    b=norm(w)
    if not b:continue
    d=dist(cand,b);n=max(len(cand),len(b))
    if d==0 or min(len(cand),len(b))>=4 and d<=2 and 4*d<=n:ls.append((d,n,ix,w))
   if ls:rows[l]=min(ls)
  best.append((len(rows),sum(a[0] for a in rows.values()),cand,rows))
 return sorted(best,key=lambda t:(-t[0],t[1],t[2]))
if __name__=='__main__':
 for i,s in enumerate(sorted(F)):
  top=calc(s)[0]
  if top[0]>=5:print(i,s,top[0],top[2],'; '.join(l+':'+w for l,(d,n,ix,w) in top[3].items()))
