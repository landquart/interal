#!/usr/bin/env python3
"""Frozen all-query search using prior experimental channel definitions. No reference labels read.
V5 reanchor archive is development-only; retain it separately, not in symmetric evaluation.
Outputs are source proposals with provenance, not accepted memberships.
"""
import collections as C,gzip,hashlib,json,pathlib as P,sqlite3,sys,time,unicodedata as U,zipfile,bz2,re
from functools import lru_cache
R=P.Path(sys.argv[1]);O=R/'64_resume';D=O/'result';OUT=O/'general';OUT.mkdir(exist_ok=True);T=time.monotonic()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def nfc(s):return U.normalize('NFC',s)
PINS={'Interal_locked_etymdb_vasmer.zip':'fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','Interal_v5_source_routes.zip':'0a69b6f6fb2e42d68cade5ec363f6b1eb2779084db8f7ca17435b437aa0793de','64_resume/paradigm/de.gz':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','64_resume/paradigm/ru.gz':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','64_resume/result/family-routes64-v2.sqlite':'dad466e34c233168d143558782bd8702c07c3aa34c5fddc70104dac2c26aaf91','64_resume/result/family-morphology64-v2.sqlite':'07c73c4848d2cc73b5d1b46637e7d0bcf137d7a3c3590498872a3418f4212d17','64_resume/result/experimental-index.sqlite':'328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef','GLeMM-2.0-39502017(4).zip':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'}
for f,h in PINS.items():need(sha(R/f)==h,'pin '+f)
LANG={'en','de','es','fr','it','ru'};LANGMAP={'латинский':'la','латинский язык':'la','древнегреческий':'grc','древнегреческий язык':'grc','греческий':'el','греческий язык':'el','праиндоевропейский':'ine-pro','праиндоевропейский язык':'ine-pro','английский':'en','немецкий':'de','французский':'fr','испанский':'es','итальянский':'it','русский':'ru','latein':'la','altgriechisch':'grc','griechisch':'el','englisch':'en','deutsch':'de','französisch':'fr','spanisch':'es','italienisch':'it','russisch':'ru','altfranzösisch':'fro','mittelfranzösisch':'frm','mittelenglisch':'enm','altenglisch':'ang','althochdeutsch':'goh','mittelhochdeutsch':'gmh','altspanisch':'osp','altitalienisch':'it-old','старофранцузский':'fro','среднефранцузский':'frm','среднеанглийский':'enm','древнеанглийский':'ang','древневерхненемецкий':'goh','средневерхненемецкий':'gmh','староиспанский':'osp'}
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']));CROSS={'a':['а'],'b':['б'],'c':['к','ц'],'d':['д'],'e':['е','э'],'f':['ф'],'g':['г'],'i':['и'],'j':['й'],'k':['к'],'l':['л'],'m':['м'],'n':['н'],'o':['о'],'p':['п'],'r':['р'],'s':['с','з'],'t':['т'],'u':['у'],'v':['в'],'x':['кс'],'z':['з']};PUNCT=str.maketrans({**{x:"'" for x in "’‘‛ʼ`´"},**{x:'-' for x in '‐‑‒–—―−﹘﹣－'}})
@lru_cache(maxsize=200000)
def norm(w):return ' '.join(nfc(''.join(c for c in U.normalize('NFD',''.join(RU.get(c,c) for c in nfc(w.strip().lower()).translate(PUNCT)).replace('ß','ss')) if not 0x300<=ord(c)<=0x36f)).split())
need(norm('Щёлкать')=='shchjolkat','normalizer')
def cross(w):
 r=['']
 for c in w:
  if c not in CROSS:return []
  r=[a+b for a in r for b in CROSS[c]]
 return r
def trie_add(t,w,v):
 if not w:return
 for c in w:t=t.setdefault(c,{})
 t['']=t.get('',0)|v
def search(t,w):
 m=0
 for i in range(len(w)):
  n=t
  for c in w[i:]:
   n=n.get(c)
   if n is None:break
   m|=n.get('',0)
 return m
base=sqlite3.connect(ro(D/'family-routes64-v2.sqlite'),uri=True);queries=[x[0] for x in base.execute('select id from query order by id')];Q={q:1<<i for i,q in enumerate(queries)};need(len(queries)==189,'queries')
seeds=list(base.execute('select query,channel,language,form,proof from seed order by query,channel,language,form,proof'));exact=C.defaultdict(int);untyped=C.defaultdict(int);lit=C.defaultdict(dict);native_lit=C.defaultdict(dict);folded=C.defaultdict(int);ru_trie={};generic_trie={};native_trie={};lang_tries=C.defaultdict(dict);native_lang_tries=C.defaultdict(dict)
for q,ch,l,w,p in seeds:
 if not w:continue
 m=Q[q];exact[l,nfc(w)]|=m;folded[l,nfc(w).casefold()]|=m
 if not l or ch=='reviewed_ancestor':untyped[norm(w)]|=m
 if not l:trie_add(generic_trie,norm(w),m);trie_add(native_trie,nfc(w).casefold(),m)
 if l in LANG:trie_add(lang_tries[l],norm(w),m);trie_add(native_lang_tries[l],nfc(w).casefold(),m)
 if l in ('','ru'):
  for v in cross(''.join(c for c in U.normalize('NFD',w.lower()) if not U.combining(c))):trie_add(ru_trie,v,m)
@lru_cache(maxsize=200000)
def formal(l,w):return search(generic_trie,norm(w))|search(lang_tries[l],norm(w)) if l in LANG else search(generic_trie,norm(w))
@lru_cache(maxsize=200000)
def plain(w):return search(generic_trie,norm(w))
def lookup(l,w):return exact.get((l,w),0)|exact.get(('',w),0)
# Store sparse channel-specific masks in a single map; masks refer to immutable all-query order.
names=['legacy_v2','v5','native_literal','native_graph','native_ancestor','native_edit1','dictionary_form','dictionary_seed','typed_link','donor_form','derived','ru_projection','untyped_link','glemm_exact','glemm_native','glemm_normalized','glemm_shared']
props=C.defaultdict(lambda:[0]*len(names));idx={n:i for i,n in enumerate(names)}
def put(l,w,ch,m):
 if m and w and l in LANG:props[l,nfc(w)][idx[ch]]|=m
base.execute('attach database ? as cat',(ro(D/'experimental-index.sqlite'),));base.execute('attach database ? as m',(ro(D/'family-morphology64-v2.sqlite'),))
for sql in ['select r.query,c.language,c.word from candidate_route r join cat.candidate c on c.id=r.candidate','select r.query,a.language,a.word from dictionary_route r join article a using(edition,line)','select r.query,o.language,o.lemma1 from m.route r join m.observation o using(source,line)','select r.query,o.language,o.lemma2 from m.route r join m.observation o using(source,line)']:
 for q,l,w in base.execute(sql):put(l,w,'legacy_v2',Q[q])
with zipfile.ZipFile(R/'Interal_v5_source_routes.zip') as z,z.open('legacy-routes.jsonl.gz') as f,gzip.GzipFile(fileobj=f) as g:
 for x in map(json.loads,g):
  for q in x['query_ids']:put(x['language'],x['record']['word'],'v5',Q[q])
print('LEGACY',len(props),flush=True)
# Whole-source native EtymDB, preserve every source node and edge used in directed closure.
with zipfile.ZipFile(R/'Interal_locked_etymdb_vasmer.zip') as z:
 groups={int(x[0]):list(map(int,x[1:])) for x in (b.decode().strip().split('\t') for b in z.open('etymdb_links_index.csv'))};need(len(groups)==79711,'groups')
 child=C.defaultdict(list);parent=C.defaultdict(list)
 for j,b in enumerate(z.open('etymdb_links_info.csv'),1):
  k,c,r=b.decode().strip().split('\t');c,r=int(c),int(r)
  for p in groups.get(r,[r]):
   child[p].append((c,j,k,r))
   if k in ('inh','bor','der','der(p)','der(s)'):parent[c].append((p,j,k,r))
 need(j==724906,'relations')
 normseeds=C.defaultdict(set)
 for l,w in folded:normseeds[w].add(l)
 def sigs(s):return {s[:i]+s[i+1:] for i in range(len(s))}
 deletes=C.defaultdict(set)
 for w in normseeds:
  for v in sigs(w):deletes[v].add(w)
 def edit1(a,b):
  if a==b:return False
  if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))==1
  if len(a)>len(b):a,b=b,a
  if len(b)!=len(a)+1:return False
  i=0
  while i<len(a) and a[i]==b[i]:i+=1
  return a[i:]==b[i+1:]
 nodes={};starts=C.defaultdict(int);fuzzy=C.defaultdict(int)
 with gzip.open(OUT/'native-seeds.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
  for j,b in enumerate(z.open('etymdb_values.csv'),1):
   x=b.rstrip(b'\r\n').decode().split('\t');i,l,w=int(x[0]),x[1],nfc(x[3]);nodes[i]=(l,w,j);m=lookup(l,w)
   if m:starts[i]|=m;log.write(js(dict(node=i,line=j,mask=hex(m),route='exact'))+'\n')
   fw=w.casefold()
   if l in LANG:
    m=search(native_trie,fw)|search(native_lang_tries[l],fw);put(l,w,'native_literal',m)
    if m:log.write(js(dict(node=i,line=j,mask=hex(m),route='literal'))+'\n')
   if i in child:
    possible=set(deletes.get(fw,()))
    for s in sigs(fw):
     if s in normseeds:possible.add(s)
     possible.update(deletes.get(s,()))
    m=0
    for s in possible:
     if edit1(fw,s):m|=folded.get((l,s),0)|folded.get(('',s),0)
    if m:fuzzy[i]|=m;log.write(js(dict(node=i,line=j,mask=hex(m),route='edit1'))+'\n')
 need(j==1885106,'native census')
# Monotone closure, source relation locators preserved; no depth limit.
with gzip.open(OUT/'native-graph.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 def closure(initial,graph,ch):
  seen=dict(initial);pending=dict(initial);todo=C.deque(sorted(initial));n=0
  while todo:
   i=todo.popleft();m=pending.pop(i,0)
   for c,line,k,r in graph.get(i,()):
    delta=m&~seen.get(c,0)
    if not delta:continue
    seen[c]=seen.get(c,0)|delta
    if c not in pending:todo.append(c)
    pending[c]=pending.get(c,0)|delta;log.write(js(dict(source=i,target=c,line=line,kind=k,raw_parent=r,mask=hex(delta),channel=ch))+'\n');n+=1
  print('CLOSURE',ch,len(seen),n,flush=True);return seen
 direct=closure(starts,child,'native_graph');anc=closure(starts,parent,'upstream');expanded=closure(anc,child,'native_ancestor');approx=closure(fuzzy,child,'native_edit1')
graph=C.defaultdict(int)
for ch,route in [('native_graph',direct),('native_ancestor',expanded),('native_edit1',approx)]:
 for i,m in route.items():
  l,w,_=nodes[i];put(l,w,ch,m)
  if l in LANG and ch!='native_edit1':graph[l,w]|=m
# Russian projection of prior source-native Latin spelling candidates.
# Exactly the existing cross-script candidate mechanism; not a new phonology rule.
# Scan pinned dictionary sources once, then apply one explicit derivation hop.
derived=[];dictionary=C.defaultdict(int);counts={};
with gzip.open(OUT/'dictionary-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 for ed,expected in [('de',1344153),('ru',2737018)]:
  c=C.Counter()
  with gzip.open(O/'paradigm'/(ed+'.gz'),'rb') as f:
   for line,b in enumerate(f,1):
    a=json.loads(b);l=a.get('lang_code');word=a.get('word')
    if l not in LANG or not isinstance(word,str) or not word:continue
    w=nfc(word);m=formal(l,w);g=graph.get((l,w),0)|lookup(l,w);direct=donor=unt=0;ev=[]
    for i,x in enumerate(a.get('etymology_links',[])):
     if not isinstance(x,list) or len(x)!=2 or not all(isinstance(v,str) for v in x):continue
     surface,target=x;page,sep,frag=target.partition('#');mm=re.search(r'\(([^()]*)\)\s*$',frag);dl=LANGMAP.get(nfc((mm.group(1) if mm else frag.strip()).lower()));a1=b1=u1=0
     for v in {nfc(page),nfc(surface)}:
      if dl:a1|=lookup(dl,v)|graph.get((dl,v),0);b1|=formal(dl,v)
      else:u1|=untyped.get(norm(v),0)|plain(v)
     if a1 or b1 or u1:ev.append([i,x,dl,hex(a1),hex(b1),hex(u1)]);direct|=a1;donor|=b1;unt|=u1
    rp=0
    if l=='ru':
     rp=search(ru_trie,w.lower());pr=''.join(RU.get(c,c) for c in w.lower()) if all(c in RU or c in '- ' for c in w.lower()) else None
     if pr is not None:rp|=graph.get(('ru',pr),0)
    for ch,v in [('dictionary_form',m),('dictionary_seed',g),('typed_link',direct),('donor_form',donor),('ru_projection',rp),('untyped_link',unt)]:put(l,w,ch,v)
    dictionary[l,w]|=m|g|direct|donor
    es=[]
    for slot,x in enumerate(a.get('derived',[])):
     if isinstance(x,dict) and isinstance(x.get('word'),str) and x['word'] and x.get('lang_code',l)==l:es.append([slot,nfc(x['word'])])
    if m or g or direct or donor or rp or unt or es:
     h=hashlib.sha256(b).hexdigest();log.write(js(dict(edition=ed,line=line,language=l,word=w,pos=a.get('pos'),raw_sha256=h,form=hex(m),seed=hex(g),typed=hex(direct),donor=hex(donor),russian=hex(rp),untyped=hex(unt),links=ev,derived=es))+'\n');c['article_routes']+=1
     for slot,v in es:derived.append((ed,line,l,w,v,slot,h))
  need(line==expected,'dictionary census');counts[ed]=dict(c);print('DICTIONARY',ed,c,len(props),flush=True)
with gzip.open(OUT/'derived-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 for ed,line,l,w,v,slot,h in derived:
  a,b=dictionary.get((l,w),0),dictionary.get((l,v),0)
  if a:put(l,v,'derived',a)
  if b:put(l,w,'derived',b)
  if a or b:log.write(js(dict(edition=ed,line=line,language=l,source=w,target=v,slot=slot,raw_sha256=h,forward=hex(a),reverse=hex(b)))+'\n')
# Exact source stem and bounded native endpoint route, same GLeMM algorithm as development.
L={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'};formal_seed=C.defaultdict(int)
@lru_cache(maxsize=200000)
def gnorm(w):return ' '.join(nfc(''.join(c for c in U.normalize('NFD',''.join(RU.get(c,c) for c in nfc(w.strip().lower())).replace('ß','ss')) if not 0x300<=ord(c)<=0x36f)).split())
for q,ch,l,w,p in seeds:
 if w and (not l or l in LANG):formal_seed[l,gnorm(w)]|=Q[q]
def gm(l,x):
 w,_,v,_,s=x[:5];return lookup(l,w)|lookup(l,v)|lookup(l,s),graph.get((l,w),0)|graph.get((l,v),0),formal_seed.get((l,gnorm(s)),0)|formal_seed.get(('',gnorm(s)),0) if s else 0
def grow(z,a):
 with z.open(a['path']) as f,bz2.BZ2File(f) as stream:
  h=stream.readline().rstrip(b'\r\n').split(b'\t');need(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'glemm schema')
  for line,b in enumerate(stream,2):
   x=b.rstrip(b'\r\n').decode().split('\t');need(len(x)==len(h),'row width');yield line,b,[nfc(v) for v in x]
with zipfile.ZipFile(R/'GLeMM-2.0-39502017(4).zip') as z,gzip.open(OUT/'glemm-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 files=sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']);need(len(files)==12,'sources');total=0
 for l in L.values():
  entries=[a for a in files if L[a['language']]==l];stem=C.defaultdict(int);n=0
  for a in entries:
   b=z.read(a['path']);need(hashlib.sha256(b).hexdigest()==a['sha256'],'glemm inner pin')
   for line,b,x in grow(z,a):
    n+=1;e,g,f=gm(l,x)
    if x[4] and (e or g):stem[x[4]]|=e|g
  total+=n
  for a in entries:
   for line,b,x in grow(z,a):
    ms=(*gm(l,x),stem.get(x[4],0) if x[4] else 0)
    if not any(ms):continue
    for w in (x[0],x[2]):
     for ch,v in zip(names[-4:],ms):put(l,w,ch,v)
    log.write(js(dict(language=l,source=a['id'],line=line,raw_sha256=hashlib.sha256(b).hexdigest(),native_fields=x,masks=[hex(m) for m in ms]))+'\n')
  print('GLEMM',l,n,flush=True)
 need(total==2802615,'glemm rows')
# Add general paradigm routes generated by separate frozen experiment. No archive labels read.
pp=O/'paradigm';receipt=json.loads((pp/'metadata.json').read_text());need(receipt['query_ids']==queries and sha(pp/'proposals.jsonl.gz')==receipt['source_proposal_sha256'],'paradigm lock');names.extend(['paradigm_native','paradigm_link','paradigm_stem']);
# Existing masks contain 17 fields; extend lazily.
for row in props.values():row.extend([0,0,0])
for x in map(json.loads,gzip.open(pp/'proposals.jsonl.gz','rt',encoding='utf8')):
 k=(x['language'],x['word']);p=props[k]
 for i,m in enumerate(x['masks']):p[17+i]|=int(m,16)
# Atomic final all-query index, one spelling key per language; all source evidence retained separately.
part=OUT/'general.sqlite.partial';dest=OUT/'general.sqlite';need(not part.exists() and not dest.exists(),'do not overwrite checkpoint');d=sqlite3.connect(part);d.executescript('create table meta(key text primary key,value text);create table query(id text primary key);create table proposal(query text references query(id),language text,word text,mask integer not null check(mask>0),primary key(query,language,word)) without rowid;');d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-65536');d.execute('pragma synchronous=FULL');d.executemany('insert into query values (?)',[(q,) for q in queries]);B={n:1<<i for i,n in enumerate(names)};paircount=C.Counter();buf=[]
with d:
 for (l,w),ms in sorted(props.items()):
  by=C.defaultdict(int)
  for ch,m in zip(names,ms):
   paircount[ch]+=m.bit_count()
   while m:
    b=m&-m;by[queries[b.bit_length()-1]]|=B[ch];m^=b
  buf.extend((q,l,w,m) for q,m in sorted(by.items()))
  if len(buf)>=20000:d.executemany('insert into proposal values (?,?,?,?)',buf);buf.clear()
 d.executemany('insert into proposal values (?,?,?,?)',buf);d.executemany('insert into meta values (?,?)',[('channels',js(B)),('query_scope','all 189 known query records; no reference memberships read'),('policy','candidate routes only')])
need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');n=d.execute('select count(*) from proposal').fetchone()[0];d.close();part.rename(dest)
rec=dict(schema='stage64-general-source-retrieval/1',source_pins=PINS,paradigm_receipt_sha256=sha(pp/'metadata.json'),query_count=len(Q),channels=B,candidate_pairs=n,channel_pairs=dict(paircount),source_counts=counts,glemm_rows=total,db_sha256=sha(dest),bytes=dest.stat().st_size,seconds=time.monotonic()-T,source_labels_opened=False,production_changed=False,scientific_acceptance=False,limitations=['V5 ancestor reanchor is not rerun here; retained separately in development v3, excluded from symmetric evaluation.','Source-native links and formal candidates are not membership proof.'])
(OUT/'receipt.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('FINISHED',js(rec),flush=True)
