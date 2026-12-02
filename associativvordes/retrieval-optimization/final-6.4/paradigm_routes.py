#!/usr/bin/env python3
"""General Latin paradigm discovery and source historical-anchor retrieval.
All 189 query metadata entries, no archived membership inputs before proposals freeze.
Proposal only: orthography, morphology, native graph, dictionary link or substring
is never sufficient to establish membership. No arbitrary caps or root clipping.
"""
import collections as C, gzip, hashlib, json, pathlib as P, re, sqlite3, sys, time, unicodedata as U, zipfile
from functools import lru_cache
R=P.Path(sys.argv[1]);O=R/'64_resume';D=O/'result';OUT=O/'paradigm';OUT.mkdir(exist_ok=True);T=time.monotonic()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
PINS={'Interal_locked_etymdb_vasmer.zip':'fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','Interal_locked_de.zip':'1cd22c632dbbb96742fa1e93370eb5717bb6c04acf0c63bde93693e5fba805b6','Interal_locked_ru.zip':'40d3760fca829ffbb94367a24372c89646295fa12fcc48263ac9e798052eb705','64_resume/result/family-routes64-v2.sqlite':'dad466e34c233168d143558782bd8702c07c3aa34c5fddc70104dac2c26aaf91'}
for fn,h in PINS.items():need(sha(R/fn)==h,'pin '+fn)
LANG={'en','de','fr','es','it','ru'};HIST={'la','grc'}
@lru_cache(maxsize=250000)
def norm(s):return U.normalize('NFC',''.join(c for c in U.normalize('NFD',s.casefold().strip()) if not U.combining(c)))
def latin(s):return norm(s).replace('j','i').replace('v','u')
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
def modern(w,l):
 w=norm(w)
 if l=='ru':w=''.join(RU.get(c,c) for c in w)
 return w
base=sqlite3.connect(ro(D/'family-routes64-v2.sqlite'),uri=True)
queries=[x[0] for x in base.execute('select id from query order by id')];Q={q:1<<i for i,q in enumerate(queries)};need(len(Q)==189,'query metadata census')
fixed=C.defaultdict(int);latin_query=C.defaultdict(int);qform={}
for q,l,w,ch in base.execute('select query,language,form,channel from seed'):
 if not w:continue
 if ch=='literal_query':qform[q]=w
 if l in ('','la') and ch in ('literal_query','reviewed_ancestor','registered_origin','prior_alignment') and w.isalpha():latin_query[latin(w)]|=Q[q]
 if ch=='reviewed_ancestor' and l in HIST:fixed[l,norm(w)]|=Q[q]
# Headword reduction is POS-specific, enumerated on historical source forms only.
# Full normative query remains intact. These are candidate alignments, not inferred roots.
END={'verb':('eo','io','o','or','are','ere','ire','ari','eri','iri','i'), 'noun':('us','um','is','es','a','o','u','e'), 'adj':('us','um','is','es','a','e'), 'name':('us','um','is','es','a','o','u','e')}
def headmatch(w,pos):
 s=latin(w);m=latin_query.get(s,0)
 for end in END.get(pos,()):
  if s.endswith(end) and len(s)>len(end):m|=latin_query.get(s[:-len(end)],0)
 return m
# Only source-tagged supine and perfect-passive participial forms supply alternative stems.
def stems(form):
 tags=set(form.get('tags',[]));w=form.get('form','')
 if not isinstance(w,str):return None
 if 'supine-i' in tags and norm(w).endswith('um') and norm(w).isalpha():return norm(w)[:-2], 'supine-i'
 if 'supine-ii' in tags and norm(w).endswith('u') and norm(w).isalpha():return norm(w)[:-1], 'supine-ii'
 if {'participle','perfect','passive'}<=tags:
  x=norm(w.split(',',1)[0].strip())
  if x.endswith('us') and x.isalpha():return x[:-2],'perfect-passive-participle'
 return None
need(stems({'form':'āctum','tags':['supine-i']})==('act','supine-i'),'supine control');need(stems({'form':'āctus, -a, -um','tags':['participle','perfect','passive']})==('act','perfect-passive-participle'),'participle control');need(stems({'form':'factum','tags':['noun']}) is None,'tag guard')
DLOCK={'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153),'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018)}
for ed,(h,n) in DLOCK.items():
 p=OUT/(ed+'.gz')
 if not p.exists():
  with zipfile.ZipFile(R/('Interal_locked_'+ed+'.zip')) as z,z.open(next(x for x in z.namelist() if x.endswith('.gz'))) as f,p.open('wb') as g:
   while b:=f.read(1024*1024):g.write(b)
 need(sha(p)==h,'dictionary '+ed)
alt=C.defaultdict(int);heads=C.defaultdict(int);paradigms=0;hist_articles=0
with (OUT/'paradigms.jsonl').open('w',encoding='utf8') as log:
 for ed,(_,n) in DLOCK.items():
  for line,b in enumerate(gzip.open(OUT/(ed+'.gz'),'rb'),1):
   a=json.loads(b);l=a.get('lang_code');w=a.get('word');p=a.get('pos')
   if l!='la' or not isinstance(w,str) or not w or 'form-of' in a.get('tags',[]):continue
   hist_articles+=1;forms=a.get('forms',[]);ss=[(i,x,stems(x)) for i,x in enumerate(forms) if isinstance(x,dict) and stems(x)]
   m=headmatch(w,p)|fixed.get(('la',norm(w)),0)
   for _,_,(s,k) in ss:m|=latin_query.get(latin(s),0)
   if not m:continue
   heads['la',latin(w)]|=m
   # Preserve literal forms, grammatical inflections (not lexical membership) and exact source locator.
   for i,x,(s,k) in ss:
    if not s:continue
    alt[s]|=m;heads['la',latin(x['form'].split(',',1)[0])]|=m;paradigms+=1
    log.write(js(dict(edition=ed,line=line,raw_sha256=hashlib.sha256(b).hexdigest(),head=w,pos=p,form_slot=i,source_form=x,stem=s,rule=k,query_mask=hex(m)))+'\n')
   for i,x in enumerate(forms):
    if not isinstance(x,dict) or not isinstance(x.get('form'),str):continue
    if 'infinitive' in x.get('tags',[]) and 'present' in x.get('tags',[]) and 'active' in x.get('tags',[]) and norm(x['form']).isalpha():heads['la',latin(x['form'])]|=m
  need(line==n,'dictionary census');print('PARADIGMS',ed,paradigms,len(alt),len(heads),flush=True)
# Preserve source IDs and exact typed arcs, with no arbitrary graph-depth limit.
with zipfile.ZipFile(R/'Interal_locked_etymdb_vasmer.zip') as z:
 nodes={};starts=C.defaultdict(int);orig=C.defaultdict(int)
 for line,b in enumerate(z.open('etymdb_values.csv'),1):
  x=b.rstrip(b'\r\n').decode().split('\t');i,l,w=int(x[0]),x[1],U.normalize('NFC',x[3]);nodes[i]=(l,w,line)
  if l=='la':
   m=heads.get((l,latin(w)),0)|fixed.get((l,norm(w)),0)
   # Historical EtymDB full forms matching a recognized Latin headword ending: candidate only.
   for p in ('verb','noun','adj'):m|=headmatch(w,p)
   if m:starts[i]|=m
  elif l=='grc' and fixed.get((l,norm(w)),0):starts[i]|=fixed[l,norm(w)]
 need(line==1885106,'native census')
 groups={int(x[0]):list(map(int,x[1:])) for x in (b.decode().strip().split('\t') for b in z.open('etymdb_links_index.csv'))};need(len(groups)==79711,'groups')
 children=C.defaultdict(list);edges=0
 for line,b in enumerate(z.open('etymdb_links_info.csv'),1):
  k,c,r=b.decode().strip().split('\t');c,r=int(c),int(r)
  if k not in ('inh','bor','der','der(p)','der(s)','cmpd+bor'):continue
  for p in groups.get(r,[r]):children[p].append((c,line,k,r));edges+=1
 need(line==724906,'relation census')
# Full monotone fixed point. Each native node/bit is propagated once per newly acquired bit.
seen=dict(starts);todo=C.deque(sorted(starts));pending=dict(starts);edge_rows=0
with gzip.open(OUT/'historical-graph.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 for i,m in sorted(starts.items()):log.write(js(dict(node=i,source_line=nodes[i][2],language=nodes[i][0],word=nodes[i][1],mask=hex(m),route='anchor'))+'\n')
 while todo:
  i=todo.popleft();m=pending.pop(i,0)
  for c,line,k,r in children.get(i,()):
   delta=m&~seen.get(c,0)
   if not delta:continue
   seen[c]=seen.get(c,0)|delta
   if c not in pending:todo.append(c)
   pending[c]=pending.get(c,0)|delta
   log.write(js(dict(parent=i,child=c,relation_line=line,relation_type=k,native_parent=r,mask=hex(delta)))+'\n');edge_rows+=1
# Native descendants provide full historical term anchors, not bare stem hypotheses.
props=C.defaultdict(lambda:[0]*3);historical=C.defaultdict(int)
for i,m in seen.items():
 l,w,line=nodes[i]
 if l in LANG:props[l,w][0]|=m
 if l=='la':historical[latin(w)]|=m
for (l,w),m in heads.items():
 if l=='la':historical[w]|=m
print('GRAPH',len(starts),len(seen),edge_rows,len(historical),len(props),flush=True)
# Formal alternate stems: literal search only, with no minimum length or candidate cutoff.
trie={}
for w,m in alt.items():
 if not w:continue
 for v in {w,w.replace('i','j'),w.replace('j','i')}:
  node=trie
  for c in v:node=node.setdefault(c,{})
  node['']=node.get('',0)|m
@lru_cache(maxsize=250000)
def formal(w):
 m=0
 for i in range(len(w)):
  node=trie
  for c in w[i:]:
   node=node.get(c)
   if node is None:break
   m|=node.get('',0)
 return m
# Typed or untyped link occurrences, with actual source link slot and full historical term.
with gzip.open(OUT/'dictionary-paradigm-routes.jsonl.gz','wt',encoding='utf8',compresslevel=1) as log:
 counts={}
 for ed,(_,n) in DLOCK.items():
  c=C.Counter()
  for line,b in enumerate(gzip.open(OUT/(ed+'.gz'),'rb'),1):
   a=json.loads(b);l=a.get('lang_code');w=a.get('word');
   if l not in LANG or not isinstance(w,str) or not w:continue
   w=U.normalize('NFC',w);m=formal(modern(w,l));h=0;links=[]
   for i,v in enumerate(a.get('etymology_links',[])):
    if not isinstance(v,list) or len(v)!=2 or not all(isinstance(t,str) for t in v):continue
    s,target=v;page,_,frag=target.partition('#');hm=historical.get(latin(s),0)|historical.get(latin(page),0)
    if hm:links.append([i,v,hex(hm)]);h|=hm
   if h or m:
    p=props[l,w];p[1]|=h;p[2]|=m;c['routed_articles']+=1
    log.write(js(dict(edition=ed,line=line,raw_sha256=hashlib.sha256(b).hexdigest(),language=l,word=w,pos=a.get('pos'),historical_mask=hex(h),stem_mask=hex(m),links=links))+'\n')
  need(line==n,'dictionary census');counts[ed]=dict(c);print('ROUTES',ed,c,len(props),flush=True)
# Native-only spellings not represented in either dictionary may still be searched via documented stems.
for l,w,line in nodes.values():
 if l in LANG:
  m=formal(modern(w,l))
  if m:props[l,w][2]|=m
with gzip.open(OUT/'proposals.jsonl.gz','wt',encoding='utf8',compresslevel=1) as f:
 for (l,w),ms in sorted(props.items()):f.write(js(dict(language=l,word=w,masks=[hex(m) for m in ms]))+'\n')
(OUT/'metadata.json').write_text(json.dumps(dict(query_ids=queries,source_pins=PINS,dictionary_pins=DLOCK,source_paradigm_forms=paradigms,source_latin_articles=hist_articles,alternate_stems=len(alt),historical_anchors=len(starts),reached_native_nodes=len(seen),propagated_native_edges=edge_rows,counts=counts,spelling_carriers=len(props),candidate_pairs=sum((m[0]|m[1]|m[2]).bit_count() for m in props.values()),source_proposal_sha256=sha(OUT/'proposals.jsonl.gz'),control_opened=False,seconds=time.monotonic()-T),indent=2,sort_keys=True)+'\n')
print('FINISHED', (OUT/'metadata.json').read_text(),flush=True)
