#!/usr/bin/env python3
"""Exact source reopening for every remaining development miss. Historical inventory is source-only.
No control membership records opened. Source carrier absence is relative to pinned sources, not a negative label.
"""
import collections as C,gzip,bz2,zipfile,sqlite3,hashlib,json,pathlib as P,sys,time,unicodedata as U
R=P.Path(sys.argv[1]);O=R/'64_resume';F=O/'final';A=O/'unresolved-final';A.mkdir(exist_ok=True);T=time.monotonic()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def nfc(w):return U.normalize('NFC',w)
fr=json.loads((F/'freeze.json').read_text());need(sha(F/'retrieval.sqlite')==fr['db_sha256'],'freeze lock');d=sqlite3.connect(ro(F/'retrieval.sqlite'),uri=True)
ref=R/'Interal_reference_projection.zip';need(sha(ref)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','reference pin')
with zipfile.ZipFile(ref) as z:
 p='projections/development/';ledger=json.loads(z.read(p+'SHA256SUMS.json'))
 def tab(k):
  b=z.read(p+k+'.jsonl');need(hashlib.sha256(b).hexdigest()==ledger[k+'.jsonl'],'ref ledger '+k);return {x['id']:x for x in map(json.loads,b.splitlines())}
 fam,lex,sense,mem,forms,ev=map(tab,('families','lexemes','senses','effective_memberships','correspondences','evidence'))
missing={};wanted=C.defaultdict(list);eligible=0
for mid,m in mem.items():
 if m['family_id'] not in fam:continue
 l=lex[m['lexeme_id']];s=sense[m['sense_id']];need(s['lexeme_id']==l['id'],'sense scope');lg,w=l['language'],nfc(l['lemma_candidate']);q=fam[m['family_id']]['element_id'];eligible+=1
 if d.execute('select 1 from proposal where query=? and language=? and word=?',(q,lg,w)).fetchone():continue
 missing[mid]=dict(id=mid,query=q,family=m['family_id'],language=lg,word=w,pos=l.get('pos'),gloss=s.get('gloss'),lexeme_id=l['id'],sense_id=s['id'],working_correspondence= forms.get(m.get('correspondence_id'),{}).get('form'),working_model_id=m.get('model_id'),archive_evidence=[dict(id=e,field=ev[e].get('field'),raw_text=ev[e].get('raw_text')) for e in m['evidence_ids'] if e in ev]);wanted[lg,w].append(mid)
need(eligible==7108 and len(missing)==1008,'development scope');d.close()
# Source-only historical inventory, all historical articles, separate from diagnosis.
DLOCK={'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153),'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018)}
articles=C.defaultdict(list);hist=C.Counter();dictionary=C.Counter();foldwanted={(l,w.casefold()) for l,w in wanted};foldcarrier=set();
with gzip.open(A/'historical-articles.jsonl.gz','wt',encoding='utf8',compresslevel=1) as h,gzip.open(A/'dictionary-missing.jsonl.gz','wt',encoding='utf8',compresslevel=1) as g:
 for ed,(pin,n) in DLOCK.items():
  path=O/'paradigm'/(ed+'.gz');need(sha(path)==pin,'source pin '+ed)
  for line,b in enumerate(gzip.open(path,'rb'),1):
   x=json.loads(b);l=x.get('lang_code');word=x.get('word')
   if not isinstance(word,str) or not word:continue
   w=nfc(word)
   if l in ('la','grc'):
    h.write(js(dict(edition=ed,line=line,raw_sha256=hashlib.sha256(b).hexdigest(),article=x))+'\n');hist[l]+=1
   if (l,w.casefold()) in foldwanted:foldcarrier.add((l,w.casefold()))
   ids=wanted.get((l,w))
   if not ids:continue
   txt=x.get('etymology_texts',[]);txt=[txt] if isinstance(txt,str) else txt or []
   if x.get('etymology_text') and isinstance(x['etymology_text'],str):txt=list(dict.fromkeys([*txt,x['etymology_text']]))
   gl=x.get('senses',[]);loc=dict(edition=ed,line=line,raw_sha256=hashlib.sha256(b).hexdigest(),pos=x.get('pos'),etymology_texts=txt,etymology_links=x.get('etymology_links',[]),glosses=[s.get('glosses',[]) for s in gl],tags=x.get('tags',[]));
   for mid in ids:articles[mid].append(loc)
   g.write(js(dict(**loc,language=l,word=w,scope_ids=ids,raw_article=x))+'\n');dictionary[ed]+=1
  need(line==n,'dictionary census');print('DICTIONARY',ed,dictionary[ed],dict(hist),flush=True)
# EtymDB exact source nodes and every typed ancestor route. No invented direction or inherited membership.
arc=R/'Interal_locked_etymdb_vasmer.zip';need(sha(arc)=='fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','native pin');nodes={};native=C.defaultdict(list);parents=C.defaultdict(list);native_fold=set()
with zipfile.ZipFile(arc) as z:
 for line,b in enumerate(z.open('etymdb_values.csv'),1):
  x=b.rstrip(b'\r\n').decode().split('\t');i,l,w=int(x[0]),x[1],nfc(x[3]);nodes[i]=(l,w,line)
  if (l,w.casefold()) in foldwanted:native_fold.add((l,w.casefold()))
  for mid in wanted.get((l,w),()):native[mid].append(i)
 need(line==1885106,'native census')
 groups={int(x[0]):list(map(int,x[1:])) for x in (b.decode().strip().split('\t') for b in z.open('etymdb_links_index.csv'))};need(len(groups)==79711,'groups')
 for line,b in enumerate(z.open('etymdb_links_info.csv'),1):
  k,c,r=b.decode().strip().split('\t');c,r=int(c),int(r)
  if k not in ('inh','bor','der','der(p)','der(s)','cmpd+bor'):continue
  for p in groups.get(r,[r]):parents[c].append((p,line,k,r))
 need(line==724906,'relation census')
 # Backward evidence only, retain raw locator and all paths, no depth cap.
 paths=C.defaultdict(list)
 with gzip.open(A/'native-missing-paths.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
  for mid,ids in sorted(native.items()):
   seen=set(ids);todo=C.deque(sorted(ids));edgeids=set()
   while todo:
    c=todo.popleft()
    for p,line,k,r in parents.get(c,()):
     key=(c,p,line)
     if key in edgeids:continue
     edgeids.add(key);paths[mid].append((c,p,line,k,r));log.write(js(dict(scope=mid,child=c,child_info=nodes[c],parent=p,parent_info=nodes[p],line=line,kind=k,raw_parent=r))+'\n')
     if p not in seen:seen.add(p);todo.append(p)
print('NATIVE',len(native),sum(len(v) for v in paths.values()),flush=True)
# Full GLeMM raw occurrences of every remaining spelling, including records absent from proposal logs.
arc=R/'GLeMM-2.0-39502017(4).zip';need(sha(arc)=='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40','glemm pin');L={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'};morph=C.defaultdict(list);total=0
with zipfile.ZipFile(arc) as z,gzip.open(A/'morphology-missing.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 for a in sorted(json.loads(z.read('source-lock.json'))['artifacts'],key=lambda x:x['id']):
  l=L[a['language']];b=z.read(a['path']);need(hashlib.sha256(b).hexdigest()==a['sha256'],'source pin');del b
  with z.open(a['path']) as f,bz2.BZ2File(f) as stream:
   h=stream.readline().rstrip(b'\r\n').split(b'\t');need(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'schema')
   for line,b in enumerate(stream,2):
    total+=1;x=b.rstrip(b'\r\n').decode().split('\t');need(len(x)==len(h),'row width');w,v=nfc(x[0]),nfc(x[2]);ids=sorted(set(wanted.get((l,w),())+wanted.get((l,v),()))) if (l,w) in wanted and (l,v) in wanted else sorted(set(wanted.get((l,w),()) or wanted.get((l,v),())))
    if not ids:continue
    r=dict(source=a['id'],line=line,raw_sha256=hashlib.sha256(b).hexdigest(),fields=x)
    for mid in ids:morph[mid].append(r)
    log.write(js(dict(**r,language=l,scope_ids=ids))+'\n')
need(total==2802615,'GLeMM census');print('MORPH',len(morph),sum(len(v) for v in morph.values()),flush=True)
# Build one worklist record per original scope, all exact articles and relation/morphology locators, no automatic membership.
ct=C.Counter();bylang=C.defaultdict(C.Counter);families=C.defaultdict(C.Counter);stats=C.Counter()
with (A/'worklist.jsonl').open('w',encoding='utf8') as f:
 for mid,m in sorted(missing.items()):
  ar=articles[mid];ni=native[mid];mo=morph[mid];exact=[a for a in ar if a['pos']==m['pos'] and m['gloss'] and any(m['gloss'] in s for s in a['glosses'])];et=[a for a in ar if a['etymology_texts']];ef=[a for a in exact if a['etymology_texts']];ps=paths[mid]
  # Native graph and GLeMM do not establish non-deformation or specific sense.
  state='exact_reading_and_etymology' if ef else 'etymology_scope_unresolved' if et else 'native_typed_ancestry' if ps else 'morphology_only' if mo else 'carrier_no_path' if ar or ni else 'casefold_only' if (m['language'],m['word'].casefold()) in foldcarrier|native_fold else 'no_exact_carrier_in_pinned_sources'
  ct[state]+=1;bylang[m['language']][state]+=1;families[m['family']][state]+=1;stats['dictionary_carrier']+=bool(ar);stats['native_carrier']+=bool(ni);stats['glemm_carrier']+=bool(mo);stats['exact_source_carrier']+=bool(ar or ni or mo)
  f.write(js(dict(**m,state=state,decision='unresolved',dictionary_articles=ar,exact_reading_articles=[dict(edition=a['edition'],line=a['line'],raw_sha256=a['raw_sha256']) for a in exact],native_nodes=[dict(node=n,language=nodes[n][0],word=nodes[n][1],line=nodes[n][2]) for n in ni],native_path_edges=len(ps),glemm_locators=[dict(source=x['source'],line=x['line'],sha256=x['raw_sha256']) for x in mo]))+'\n')
r=dict(schema='stage64-development-unresolved-audit/1',freeze_sha256=fr['db_sha256'],reference_sha256=sha(ref),records=len(missing),states=dict(ct),by_language=bylang,by_family=families,source_carrier_counts=dict(stats),historical_inventory=dict(hist),dictionary_articles=dict(dictionary),native_path_count=sum(len(v) for v in paths.values()),glemm_occurrences=sum(len(v) for v in morph.values()),worklist_sha256=sha(A/'worklist.jsonl'),historical_inventory_sha256=sha(A/'historical-articles.jsonl.gz'),new_memberships=0,control_opened=False,seconds=time.monotonic()-T)
(A/'receipt.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print('DONE',js({k:r[k] for k in ('records','states','source_carrier_counts','historical_inventory','seconds')}),flush=True)
