#!/usr/bin/env python3
"""Owner-authorized new scopes; targeted source pass, never automatic memberships.
The frozen pre-owner evaluation is not reused as post-owner independent quality.
"""
import collections as C, csv, gzip, hashlib, io, json, pathlib as P, re, sqlite3, sys, unicodedata as U, zipfile, bz2
R=P.Path(sys.argv[1]); O=P.Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(b,m):
 if not b:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def nfc(w):return U.normalize('NFC',w)
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
def norm(w):return ''.join(c for c in U.normalize('NFD',''.join(RU.get(c,c) for c in w.casefold())) if not U.combining(c))
PINS={'Interal_locked_etymdb_vasmer.zip':'fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','Interal_locked_de.zip':'1cd22c632dbbb96742fa1e93370eb5717bb6c04acf0c63bde93693e5fba805b6','Interal_locked_ru.zip':'40d3760fca829ffbb94367a24372c89646295fa12fcc48263ac9e798052eb705','GLeMM-2.0-39502017(4).zip':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'}
for p,h in PINS.items():need(sha(R/p)==h,p)
owner=json.loads((R/'owner64/owner-decisions.json').read_text());q={f['form']:f['id'] for f in owner['families']};need(set(q)=={'just','cit','don'},'scope')
Q={k:1<<i for i,k in enumerate(sorted(q))}; LANG={'de','en','es','fr','it','ru'}; LL={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
# Actual authorized forms and explicit historical anchors. i/j is a search variant only.
anchors={('la','iustus'):Q['just'],('fr','cité'):Q['cit'],('la','donare'):Q['don']}; patterns={'just':Q['just'],'iust':Q['just'],'cit':Q['cit'],'don':Q['don']}
def literal(w):
 s=norm(w);m=0
 for p,b in patterns.items():
  if p in s:m|=b
 return m
exact=C.defaultdict(int)
for (l,w),m in anchors.items():exact[l,w]|=m
for e in owner['entries']:
 for f in owner['families']:
  if e['to_family']==f['id']:exact[e['language'],e['word']]|=Q[f['form']]
proposals=C.defaultdict(int);by=C.Counter()
# Stable bits describe retrieval channels; raw witnesses preserved independently.
CHANNEL={'formal':1,'native_graph':2,'dictionary_etymology':4,'dictionary_derived':8,'glemm':16,'owner_exact':32}
def emit(log,l,w,m,ch,witness):
 if not m or l not in LANG or not w:return
 w=nfc(w)
 for k,b in Q.items():
  if m&b:proposals[q[k],l,w]|=CHANNEL[ch];by[ch]+=1;log.write(js(dict(query=q[k],language=l,word=w,channel=ch,witness=witness))+'\n')
with gzip.open(O/'new-scope-evidence.jsonl.gz','wt',encoding='utf-8',compresslevel=1) as log:
 for e in owner['entries']:
  for f in owner['families']:
   if e['to_family']==f['id']:emit(log,e['language'],e['word'],Q[f['form']],'owner_exact',dict(sense=e['sense_id'],lexeme=e['lexeme_id'],decisions=e['decisions']))
 with zipfile.ZipFile(R/'Interal_locked_etymdb_vasmer.zip') as z:
  groups={int(a[0]):list(map(int,a[1:])) for a in (b.decode().strip().split('\t') for b in z.open('etymdb_links_index.csv'))};need(len(groups)==79711,'groups')
  nodes={};start=C.defaultdict(int);children=C.defaultdict(list)
  for line,b in enumerate(z.open('etymdb_values.csv'),1):
   x=b.rstrip(b'\r\n').decode().split('\t');i,l,w=int(x[0]),x[1],nfc(x[3]);nodes[i]=(l,w,line)
   start[i]|=exact.get((l,w),0) if (l,w) in anchors else 0
   if not start[i]:start.pop(i,None)
   if l in LANG:emit(log,l,w,literal(w),'formal',dict(source='EtymDB',line=line,node=i,raw_sha256=hashlib.sha256(b).hexdigest()))
  need(line==1885106,'values')
  for line,b in enumerate(z.open('etymdb_links_info.csv'),1):
   k,c,p=b.decode().strip().split('\t');c,p=int(c),int(p)
   if k not in ('inh','bor','der','der(p)','der(s)'):continue
   for a in groups.get(p,[p]):children[a].append((c,line,k,p))
  need(line==724906,'edges');seen=dict(start);todo=C.deque(sorted(start));pending=dict(start)
  with gzip.open(O/'new-scope-native-paths.jsonl.gz','wt',encoding='utf-8',compresslevel=1) as paths:
   for i,m in sorted(start.items()):paths.write(js(dict(seed=i,mask=m,source='EtymDB',line=nodes[i][2]))+'\n')
   while todo:
    a=todo.popleft();m=pending.pop(a,0)
    for c,line,k,p in children.get(a,[]):
     delta=m&~seen.get(c,0)
     if not delta:continue
     seen[c]=seen.get(c,0)|delta;paths.write(js(dict(parent=a,child=c,line=line,kind=k,raw_parent=p,mask=delta))+'\n')
     if c not in pending:todo.append(c)
     pending[c]=pending.get(c,0)|delta
  graph=C.defaultdict(int)
  for i,m in seen.items():
   l,w,line=nodes[i];graph[l,w]|=m;emit(log,l,w,m,'native_graph',dict(source='EtymDB',node=i,line=line,path_log='new-scope-native-paths.jsonl.gz'))
  del nodes,children,groups,seen
 print('native',len(proposals),flush=True)
 dictionary=C.defaultdict(int);derived=[];census={}
 for ed,total,inner in [('de',1344153,'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'),('ru',2737018,'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da')]:
  # Hash compressed member without extracting/rebuilding catalog.
  with zipfile.ZipFile(R/f'Interal_locked_{ed}.zip') as z:
   name=next(n for n in z.namelist() if n.endswith('.gz'))
   with z.open(name) as f:need(hashlib.file_digest(f,'sha256').hexdigest()==inner,'dictionary pin '+ed)
   with z.open(name) as raw,gzip.GzipFile(fileobj=raw) as stream:
    for line,b in enumerate(stream,1):
     a=json.loads(b);l=a.get('lang_code');w=a.get('word')
     if l not in LANG or not isinstance(w,str) or not w:continue
     w=nfc(w);m=literal(w);d=0;slots=[]
     for i,x in enumerate(a.get('etymology_links',[])):
      if not isinstance(x,list) or len(x)!=2 or not all(isinstance(s,str) for s in x):continue
      surf,target=x;page=target.partition('#')[0];bmask=literal(surf)|literal(page)
      for ll in ('la','fr','grc',l):bmask|=graph.get((ll,page),0)|exact.get((ll,page),0)
      if bmask:d|=bmask;slots.append([i,x,bmask])
     # Store only source evidence actually used; links of uncertain type are candidates.
     if m or d:
      h=hashlib.sha256(b).hexdigest();dictionary[l,w]|=m|d
      if m:emit(log,l,w,m,'formal',dict(edition=ed,line=line,raw_sha256=h))
      if d:emit(log,l,w,d,'dictionary_etymology',dict(edition=ed,line=line,raw_sha256=h,slots=slots,etymology_texts=a.get('etymology_texts',[])))
     for i,x in enumerate(a.get('derived',[])):
      if isinstance(x,dict) and isinstance(x.get('word'),str) and x.get('lang_code',l)==l:derived.append((ed,line,l,w,nfc(x['word']),i,hashlib.sha256(b).hexdigest()))
   need(line==total,'dictionary count');census[ed]=line
  print(ed,len(proposals),flush=True)
 for ed,line,l,w,v,slot,h in derived:
  m=dictionary.get((l,w),0)|graph.get((l,w),0)
  if m:emit(log,l,v,m,'dictionary_derived',dict(edition=ed,line=line,slot=slot,base=w,raw_sha256=h))
 del derived
 with zipfile.ZipFile(R/'GLeMM-2.0-39502017(4).zip') as z:
  lock=json.loads(z.read('source-lock.json'));counts=0
  for a in sorted(lock['artifacts'],key=lambda x:x['id']):
   l=LL[a['language']];need(hashlib.sha256(z.read(a['path'])).hexdigest()==a['sha256'],'glemm source pin')
   with z.open(a['path']) as f,bz2.BZ2File(f) as stream:
    h=stream.readline().rstrip(b'\r\n').split(b'\t');need(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'glemm schema')
    for line,b in enumerate(stream,2):
     x=b.rstrip(b'\r\n').decode().split('\t');need(len(x)==len(h),'row width');w,_,v,_,s=x[:5];counts+=1;m=literal(s)|exact.get((l,w),0)|exact.get((l,v),0)|graph.get((l,w),0)|graph.get((l,v),0)
     if m:
      proof=dict(source=a['id'],line=line,raw_sha256=hashlib.sha256(b).hexdigest(),fields=x)
      emit(log,l,w,m,'glemm',proof);emit(log,l,v,m,'glemm',proof)
  need(counts==2802615,'glemm count')
 print('glemm',len(proposals),flush=True)
db=O/'new-scopes.sqlite';need(not db.exists(),'fresh output');d=sqlite3.connect(db);d.executescript('create table query(id text primary key,form text not null);create table proposal(query text references query(id),language text,word text,mask integer check(mask>0),primary key(query,language,word)) without rowid;create table meta(key text primary key,value text);');d.execute('pragma foreign_keys=on')
with d:
 d.executemany('insert into query values (?,?)',[(v,k) for k,v in sorted(q.items())]);d.executemany('insert into proposal values (?,?,?,?)',[(a,b,c,m) for (a,b,c),m in sorted(proposals.items())]);d.executemany('insert into meta values (?,?)',[(k,js(v)) for k,v in [('pins',PINS),('channels',CHANNEL),('owner_sha256',sha(R/'owner64/owner-decisions.json'))]])
need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'integrity');per=d.execute('select query,language,count(*) from proposal group by query,language').fetchall();d.close();receipt=dict(schema='stage64-owner-scope-search/1',source_pins=PINS,queries=q,source_rows={**census,'glemm':counts,'native':1885106},pairs=len(proposals),by_query_language=per,evidence_events=dict(by),database_sha256=sha(db),evidence_sha256=sha(O/'new-scope-evidence.jsonl.gz'),path_sha256=sha(O/'new-scope-native-paths.jsonl.gz'),canonical_memberships_added=0,production_changed=False,control_reused=False)
(O/'new-scope-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(js(receipt),flush=True)
