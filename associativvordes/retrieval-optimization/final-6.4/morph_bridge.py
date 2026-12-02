#!/usr/bin/env python3
"""Source-only GLeMM endpoint/stem search + one bounded stem bridge. No reference labels."""
import collections as C,gzip,bz2,zipfile,sqlite3,hashlib,json,pathlib as P,sys,time,unicodedata as U
from functools import lru_cache
R=P.Path(sys.argv[1]);O=R/'64_resume';D=O/'result';OUT=O/'bridge';OUT.mkdir(exist_ok=True);T=time.monotonic()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def nfc(w):return U.normalize('NFC',w)
PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40';arc=R/'GLeMM-2.0-39502017(4).zip';need(sha(arc)==PIN,'GLeMM pin')
base=D/'family-routes64-v2.sqlite';need(sha(base)=='dad466e34c233168d143558782bd8702c07c3aa34c5fddc70104dac2c26aaf91','seed pin');d=sqlite3.connect(ro(base),uri=True);qs=[r[0] for r in d.execute('select id from query order by id')];Q={q:1<<i for i,q in enumerate(qs)}
L={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']));CROSS={'a':['а'],'b':['б'],'c':['к','ц'],'d':['д'],'e':['е','э'],'f':['ф'],'g':['г'],'i':['и'],'j':['й'],'k':['к'],'l':['л'],'m':['м'],'n':['н'],'o':['о'],'p':['п'],'r':['р'],'s':['с','з'],'t':['т'],'u':['у'],'v':['в'],'x':['кс'],'z':['з']};PUNCT=str.maketrans({**{x:"'" for x in "’‘‛ʼ`´"},**{x:'-' for x in '‐‑‒–—―−﹘﹣－'}})
@lru_cache(maxsize=200000)
def norm(w):return ' '.join(nfc(''.join(c for c in U.normalize('NFD',''.join(RU.get(c,c) for c in nfc(w.strip().lower()).translate(PUNCT)).replace('ß','ss')) if not U.combining(c))).split())
def cross(w):
 p=['']
 for c in w:
  if c not in CROSS:return []
  p=[a+b for a in p for b in CROSS[c]]
 return p
def add(t,w,m):
 if not w:return
 for c in w:t=t.setdefault(c,{})
 t['']=t.get('',0)|m
def find(t,w):
 m=0
 for i in range(len(w)):
  v=t
  for c in w[i:]:
   v=v.get(c)
   if v is None:break
   m|=v.get('',0)
 return m
trie={};local=C.defaultdict(dict);rt={};alt={}
for q,l,w,ch in d.execute('select query,language,form,channel from seed'):
 if not w:continue
 if not l:add(trie,norm(w),Q[q])
 elif l in L.values():add(local[l],norm(w),Q[q])
 if not l or l=='ru':
  for v in cross(norm(w)):add(rt,v,Q[q])
d.close()
p=O/'paradigm/paradigms.jsonl';parahash=sha(p)
for r in map(json.loads,p.open()):
 for v in {r['stem'],r['stem'].replace('i','j'),r['stem'].replace('j','i')}:
  add(alt,norm(v),int(r['query_mask'],16))
  for x in cross(norm(v)):add(rt,x,int(r['query_mask'],16))
@lru_cache(maxsize=300000)
def masks(l,w):
 n=norm(w);return find(trie,n)|find(local[l],n)|(find(rt,w.lower()) if l=='ru' else 0),find(alt,n)
need(norm('Щёлкать')=='shchjolkat','normalizer')
general=O/'general/general.sqlite';rec=json.loads((O/'general/receipt.json').read_text());need(sha(general)==rec['db_sha256'],'general lock');g=sqlite3.connect(ro(general),uri=True);B=rec['channels'];anchor=sum(B[x] for x in ('native_graph','native_ancestor','typed_link','paradigm_native','paradigm_link'))
channels=['glemm_endpoint_literal','glemm_stem_literal','glemm_paradigm_form','glemm_linked_stem'];counts={};total=0
with zipfile.ZipFile(arc) as z:
 arts=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);need(len(arts)==12,'files')
 def rows(a):
  with z.open(a['path']) as f,bz2.BZ2File(f) as stream:
   h=stream.readline().rstrip(b'\r\n').split(b'\t');need(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'schema')
   for n,raw in enumerate(stream,2):
    x=raw.rstrip(b'\r\n').decode().split('\t');need(len(x)==len(h),'row width');yield n,raw,[nfc(v) for v in x]
 for l in L.values():
  files=[a for a in arts if L[a['language']]==l];linked=C.defaultdict(int)
  for q,w in g.execute('select query,word from proposal where language=? and mask & ? <> 0',(l,anchor)):linked[w]|=Q[q]
  stem=C.defaultdict(int);inventory=set();n=0
  for a in files:
   b=z.read(a['path']);need(len(b)==a['bytes'] and hashlib.sha256(b).hexdigest()==a['sha256'],'source pin');del b
   for line,raw,x in rows(a):
    w,_,v,_,s=x[:5];n+=1;inventory.update((w,v));m=linked.get(w,0)|linked.get(v,0)
    if s and m:stem[s]|=m
  total+=n;props=C.defaultdict(lambda:[0]*4);routed=0
  with gzip.open(OUT/(l+'-routes.jsonl.gz'),'wt',encoding='utf8',compresslevel=1) as log:
   for a in files:
    for line,raw,x in rows(a):
     w,_,v,_,s=x[:5];wm,wa=masks(l,w);vm,va=masks(l,v);sm,sa=masks(l,s);ms=(wm|vm,sm,wa|va|sa,stem.get(s,0) if s else 0)
     if not any(ms):continue
     routed+=1
     for word in (w,v):
      if word:
       for i,m in enumerate(ms):props[word][i]|=m
     log.write(js(dict(language=l,source=a['id'],line=line,raw_sha256=hashlib.sha256(raw).hexdigest(),native_fields=x,masks=[hex(m) for m in ms]))+'\n')
  path=OUT/(l+'-proposals.jsonl.gz');ct=C.Counter()
  with gzip.open(path,'wt',encoding='utf8',compresslevel=1) as f:
   for word,ms in sorted(props.items()):
    for k,m in zip(channels,ms):ct[k]+=m.bit_count()
    f.write(js(dict(language=l,word=word,masks=[hex(m) for m in ms]))+'\n')
  with gzip.open(OUT/(l+'-carriers.jsonl.gz'),'wt',encoding='utf8',compresslevel=1) as f:
   for word in sorted(inventory):
    if word:f.write(js(word)+'\n')
  counts[l]=dict(rows=n,routed_rows=routed,carrier_spellings=len(inventory),routed_spellings=len(props),linked_stems=len(stem),channel_pairs=dict(ct),proposals_sha256=sha(path));print(l,js(counts[l]),flush=True)
need(total==2802615,'census');g.close();r=dict(schema='stage64-morph-bridge/1',source_sha256=PIN,seed_sha256=sha(base),paradigms_sha256=parahash,general_sha256=rec['db_sha256'],query_ids=qs,channels=channels,source_rows=total,counts=counts,seconds=time.monotonic()-T,source_labels_opened=False,canonical_memberships_added=0,production_changed=False)
(OUT/'receipt.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FINISHED',js(r),flush=True)
