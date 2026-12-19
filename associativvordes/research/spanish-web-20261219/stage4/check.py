from process import *
import json
def check(i,spec):
 p,q=paths(i)
 m=j.loads(q.read_bytes())
 assert m['model']==MODEL and m['spec']==spec and m['i']==i and m['sha256']==sha(p)
 rows=records(i,spec)
 data=z.ZstdDecompressor().decompress(p.read_bytes()).splitlines()
 pos=collections.Counter();sent=0;gaps=[];multi=0
 for (key,t),line in zip(rows,data,strict=True):
  k,doc=j.loads(line)
  assert key==k and doc
  last=0
  for s in doc:
   assert s;sent+=1
   for a,b,ws in s:
    assert last<=a<b<=len(t) and ws,(i,k,last,a,b)
    if t[last:a].strip():gaps.append([key,last,a])
    for w,l,u,f in ws:
     w=w or t[a:b];l=l or w
     assert w and l and u
     pos[u]+=1
    multi+=len(ws)>1
    last=b
  if t[last:].strip():gaps.append([key,last,len(t)])
 assert pos==m['pos'] and sum(pos.values())==m['words'] and sent==m['sentences']
 return [i,m['sha256'],len(rows),spec[-1],sent,multi,pos,gaps]
def audit(again=False):
 items=plan();verified={};pending=[];bad={}
 old=Path('verified.json')
 if old.exists() and not again:
  verified={r[0]:r for r in j.loads(old.read_bytes())}
 for i,spec in enumerate(items):
  p,q=paths(i)
  if not q.exists() or not p.exists():
   verified.pop(i,None);pending.append(i);continue
  if i in verified and verified[i][1]==sha(p) and j.loads(q.read_bytes())['sha256']==verified[i][1]:continue
  try:verified[i]=check(i,spec)
  except Exception as e:
   verified.pop(i,None);bad[i]=repr(e)
 v=[verified[k] for k in sorted(verified)];pos=collections.Counter()
 for r in v:pos.update(r[6])
 d=dict(model=MODEL,parts=len(items),verified=len(v),pending=len(pending),invalid=bad,documents=sum(r[2] for r in v),input_words=sum(r[3] for r in v),sentences=sum(r[4] for r in v),multiword_tokens=sum(r[5] for r in v),gaps=sum(len(r[7]) for r in v),words=sum(pos.values()),pos=pos)
 save(old,j.dumps(v));save(Path('progress.json'),j.dumps(d,option=j.OPT_INDENT_2|j.OPT_SORT_KEYS))
 print({k:x for k,x in d.items() if k!='pos'},flush=True)
 if not pending and not bad:assert d['input_words']==257114947 and d['documents']==518404
 return d
if __name__=='__main__':audit('--full' in sys.argv)
