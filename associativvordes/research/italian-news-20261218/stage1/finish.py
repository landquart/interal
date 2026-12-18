import orjson as js,sys,re,collections,hashlib,itertools
from pathlib import Path
src,w,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
word=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
def rows(ext=''):
 for j in range(48):
  with open(w/('p%03d'%j+ext),'rb') as f:yield from f
cuts=collections.defaultdict(list);refs=set()
for line in open(w/'repeats'):
 d,a,b,p,k,kind=line.split()
 d,a,b,p,k=map(int,(d,a,b,p,k));assert d>p and b>a
 cuts[d].append((a,b,p,k,kind));refs.add(p)
stats={a:collections.Counter() for a in 'LIF'}
labels=collections.Counter();removed=collections.Counter();changes=collections.Counter()
anchors={};seen={};literal={}
def write(f,obj):f.write(js.dumps(obj)+b'\n')
def key(s):return hashlib.sha256(s).digest()[:16]
with open(src/'corpus.jsonl','rb') as inp,open(out/'corpus.jsonl','wb') as data,open(out/'clean.txt','wb') as txt,open(out/'audit.jsonl','wb') as log,open(out/'review.jsonl','wb') as review:
 for d,(raw,line,tokens) in enumerate(zip(inp,rows(),rows('.words'),strict=True)):
  r=js.loads(raw);ident,t,n,(flags,drop,rv),langs=js.loads(line)
  assert ident==r['id'] and n==r['words']
  st=stats[ident[0]];st['input']+=1;st['word_input']+=n
  labels.update(langs)
  for label,freq in flags:changes[label]+=freq
  for x in drop:removed[x[1]]+=1
  if d in refs:anchors[d]=(ident,tokens.split())
  count=tokens.count(b' ')+1 if tokens.strip() else 0
  st['word_pre_dedup']+=count
  reasons=[];chunks=[]
  if d in cuts:
   ts=tokens.split();matches=list(word.finditer(t));assert len(matches)==len(ts)
   start=0
   def edge(j):
    if not j:return 0
    left=matches[j-1].end()
    num=re.search(r'\d',t[left:matches[j].start()])
    return left+num.start() if num else matches[j].start()
   for a,b,p,k,kind in cuts[d]:
    who,prev=anchors[p];assert ts[a:b]==prev[k:k+b-a] and start<=a<b<=count
    if a>start:chunks.append((t[edge(start):edge(a)].strip(),b' '.join(ts[start:a])))
    reasons.append([a,b,who,k,kind]);start=b;st[kind+'_cuts']+=1;st[kind+'_words']+=b-a
    if who[0]!=ident[0]:st['cross_source_cuts']+=1
   if start<count:chunks.append((t[edge(start):].strip(),b' '.join(ts[start:])))
  elif count:chunks=[(t,tokens.rstrip(b'\n'))]
  kept=[];total=0
  for s,tokenline in chunks:
   h=key(tokenline);size=tokenline.count(b' ')+1
   z=key(s.encode())
   if h in seen or z in literal:
    reasons.append(['residual',seen.get(h) or literal[z],size]);st['residual_words']+=size;continue
   seen[h]=ident;literal[z]=ident
   kept.append(s);total+=size
  st['word_output']+=total
  if kept:
   st['output']+=1
   r.pop('exclude',None);r.update(text='\n'.join(kept),words=total)
   if reasons:r['context_before_dedup']=t
   write(data,r);txt.write(r['text'].encode()+b'\n')
   if rv:
    write(review,[ident,rv]);st['review_rows']+=1
  else:st['discarded']+=1
  if flags or drop or reasons or not kept or total!=n:
   write(log,dict(id=ident,before=n,after=total,changes=flags,removed=drop,repeats=reasons))
  if d%200000==0:print(d,flush=True)
assert d+1==1117958
assert sum(st['word_input'] for st in stats.values())==49483201
for st in stats.values():
 assert st['word_output']==st['word_pre_dedup']-sum(st[k+'_words'] for k in ['span','exact','residual'])
result=dict(sources=stats,transformations=changes,dropped_segments=removed,language_top1=labels)
(out/'report.json').write_bytes(js.dumps(result,option=js.OPT_INDENT_2|js.OPT_SORT_KEYS)+b'\n')
print(stats)
