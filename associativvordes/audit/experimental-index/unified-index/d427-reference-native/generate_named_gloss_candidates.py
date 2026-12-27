"""Independent complementary search: named Latin/Greek base with an external English gloss, modern descendants, then a PWN sense/primary check.
No SQLite, Interal labels, reference words, ranks or owner family IDs as inputs. Leaves uninspected routes pending, not negative.
"""
import json,gzip,zipfile,hashlib,sys,pathlib,time,re,collections,unicodedata
L6={'en','de','fr','es','it','ru'}; donors={'la','grc'};valid_edges={'inh','bor','der','der(p)','der(s)','cmpd+bor'}
def digest(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def generate(terms,links,wn,output):
 s=time.monotonic();assert digest(terms)=='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54' and digest(links)=='d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10' and digest(wn)=='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59'
 z=zipfile.ZipFile(wn);en=collections.defaultdict(set)
 for pn,fn in [('n','noun'),('v','verb')]:
  for b in z.read('wordnet/data.'+fn).splitlines():
   if not b[:8].isdigit():continue
   a=b.split(b'|')[0].decode().split()
   for i in range(int(a[3],16)):en[a[4+2*i].replace('_',' ').lower(),pn].add(a[0]+'-'+pn)
 terms_by={};src={}
 for line in open(terms):
  a=line.rstrip('\n').split('\t',4)
  if len(a)<4:continue
  i=int(a[0]);l=a[1];w=a[3].strip()
  if not w:continue
  terms_by[i]=(l,w)
  if l not in donors or len(a)<5 or not w[0].isalpha() or ' ' in w or not w[-1].isalpha():continue
  g=a[4].strip().lower();pns=('n','v')
  if g.startswith('to '):g=g[3:];pns=('v',)
  elif g.startswith('a '):g=g[2:];pns=('n',)
  elif g.startswith('an '):g=g[3:];pns=('n',)
  if not re.fullmatch('[a-z]+(?: [a-z]+){0,2}',g):continue
  scopes=set.union(set(),*(en.get((g,p),set()) for p in pns))
  if scopes:src[i]=(l,w,g,sorted(scopes))
 edges=collections.defaultdict(list)
 for j,line in enumerate(open(links),1):
  ty,ch,pa=line.split('\t');i,k=int(ch),int(pa)
  if ty in valid_edges and k>0 and i in terms_by and k in terms_by and k!=i:edges[k].append((i,j))
 rows=[];buckets=collections.Counter();pairs=0
 for i,(l,w,g,scopes) in sorted(src.items()):
  seen={i};stack=[(i,[])];hits=collections.defaultdict(dict)
  for dep in range(3): # retrieval depth only. More remote paths NEVER produce negative decisions.
   nxt=[]
   for node,path in stack:
    for child,j in edges.get(node,()):
     if child in seen:continue
     seen.add(child);lp=path+[j];cl,cw=terms_by[child];nxt.append((child,lp))
     if cl in L6 and cw and len(cw.split())==1 and cw[0].isalpha() and cw[-1].isalpha() and not cw.startswith('*'):
      hits[cl].setdefault(cw.lower(),[child,lp])
   stack=nxt
  n=len(hits);buckets[n]+=1;pairs+=len(scopes)
  if n>=3: # high-priority pool only, based on the three-country minimum common to both candidate profiles; not admission.
   ev=[[cl,k,v[0],v[1]] for cl in sorted(hits) for k,v in sorted(hits[cl].items())];rows.append([i,l,w,g,scopes,ev])
 out=dict(named_origins=len(src),potential_source_sense_pairs=pairs,national_retrieval_histogram=dict(buckets),retained_priority=rows,depth=3);packed=gzip.compress(json.dumps(out,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode(),mtime=0);pathlib.Path(output).write_bytes(packed);print(len(src),len(rows),sum(len(x[4]) for x in rows),len({t for x in rows for t in x[4]}),buckets,round(time.monotonic()-s,3),len(packed),hashlib.sha256(packed).hexdigest())
if __name__=='__main__':generate(*sys.argv[1:])
