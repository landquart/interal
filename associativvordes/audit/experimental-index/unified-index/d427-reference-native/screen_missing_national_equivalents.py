"""Find MISSING national dictionary senses to verify; resemblance alone never proves same sense or type 3."""
import re,ast,sys,pathlib,unicodedata,json,gzip,collections,functools,hashlib,time
from prepare_shared_candidate_inputs import key
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
norm=functools.lru_cache(maxsize=60000)(norm)
@functools.lru_cache(maxsize=200000)
def ok(a,b):
 if a==b:return True
 if min(len(a),len(b))<4 or abs(len(a)-len(b))>min(2,max(len(a),len(b))//4):return False
 return calc(a,b)[2]==1
def deletes(w):
 k=min(2,(len(w)+2)//4);a={w};b={w}
 for _ in range(k):
  b={s[:i]+s[i+1:] for s in b for i in range(len(s))};a|=b
 return a
def run():
 s=time.monotonic();forms=json.load(gzip.open('r78-national-headwords.PRIVATE.gz'));T=json.load(gzip.open('r78-shared.local.gz'))['targets'];D={};by=collections.defaultdict(set)
 for l,words in forms.items():
  for w in words:
   if w.isalpha():D[key(l,w)]=norm(w);by[l,norm(w)].add(key(l,w))
 queries=[]
 for t,ls in T.items():
  use={l:{D[k] for k in ks if k in D} for l,ks in ls.items()}
  for a in set.union(set(),*use.values()):
   matched=tuple(l for l,ws in use.items() if any(ok(a,b) for b in ws))
   if len(matched)==4:queries.append((t,a,tuple(sorted(set(forms)-set(matched)))))
 need=collections.defaultdict(set)
 for t,a,ls in queries:
  for l in ls:need[l].add(a)
 result=collections.defaultdict(set)
 for l,anchors in need.items():
  idx=collections.defaultdict(set)
  for a in anchors:
   for idxkey in deletes(a):idx[idxkey].add(a)
  for lang,b in by:
   if lang!=l:continue
   candidates=set.union(set(),*(idx.get(k,set()) for k in deletes(b)))
   for a in candidates:
    if ok(a,b):result[l,a].update(by[l,b])
 rows=[]
 for t,a,ls in sorted(set(queries)):
  for l in ls:
   additions=result[l,a]-set(T[t].get(l,[]))
   if additions:rows.append([t,a,l,sorted(additions)])
 pathlib.Path('r80-dictionary-followups.local.gz').write_bytes(gzip.compress(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
 print('targets',len(T),'quartet_anchor_queries',len(queries),'additional_country_checks',len(rows),'unique_target_followups',len({r[0] for r in rows}),'seconds',round(time.monotonic()-s,3),flush=True)
 for t,l,w in [('06149484-n','es','economía'),('07546844-n','it','misantropia')]:print(t,any(tt==t and ll==l and key(l,w) in v for tt,a,ll,v in rows))
if __name__=='__main__':run()
