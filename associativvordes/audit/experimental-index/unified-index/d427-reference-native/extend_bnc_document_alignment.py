"""Concordance sourcing ONLY, not linguistic evidence by itself. Independent disjoint non-target controls uniquely identify the same original document in each panel, verify every nominated literal form count, discard conflicts. Never map by document length alone."""
from pathlib import Path
import collections as C,sys,re,lzma,zipfile,hashlib,html,json,gzip,heapq,time
B,D,out=map(Path,sys.argv[1:]);s=time.monotonic();sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
pins={'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','bnc-doc.num.xz':'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040','en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05','edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'}
for f,h in pins.items():assert sha(B/f)==h
lookup=json.load(gzip.open(B/'en_lookup.gz'));want=set('sex space eagle flute mummy martyr syllable copy hair present cause colony codex code captain hearer tongue hear fire comb torture pain anguish chest potential blend hear receive gather teach keep hold eye heart peace salt bread rule foot hand anatomy'.split());forms={};pool=[]
with (B/'bnc-clean2.num').open() as f:
 for a in map(lambda x:x.rstrip().split('\t'),f):
  w=a[0];base=lookup.get(w,w)
  if base in want:forms[w.encode()]=base
  elif len(a)==5 and re.fullmatch('[a-z]{5,13}',w) and 6<=int(a[4])<=180:pool.append(w)
def hh(v):return hashlib.sha256(v).digest()
# Technical retrieval sizes mean absent/unlinked identity remains unresolved; not an Interal threshold.
anchors=sorted(pool,key=lambda w:hh(('R78 independent doc controls '+w).encode()))[:6500];cs={w.encode():i%2 for i,w in enumerate(anchors)};vocab=set(cs)|set(forms)
legacy=C.defaultdict(dict);duplicates=set();seen=set();prev=b''
with lzma.open(B/'bnc-doc.num.xz','rb') as f:
 for i,b in enumerate(f,1):
  w,n,x=b.split();d=int(x)
  if w!=prev:prev=w;seen=set()
  if d in seen:duplicates.add(d)
  seen.add(d)
  if w in vocab:legacy[w][d]=(int(n),i)
inv=C.defaultdict(lambda:C.defaultdict(set));old_docs=set()
for w,L in legacy.items():
 for d,(n,_) in L.items():
  if d not in duplicates:inv[w][n].add(d);old_docs.add(d)
known_data=gzip.decompress((D/'bnc-exact-independent-document-control-links.jsonl.gz').read_bytes());assert hashlib.sha256(known_data).hexdigest()=='6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0'
known={q['document']:q['legacy_length_not_identity'] for q in map(json.loads,known_data.splitlines()) if q['raw_has_two_independent_control_matches'] and sum(map(len,q['matched_controls']))==sum(map(len,q['controls_both_sources_nonzero_or_present']))};assert len(known)==674
WWW=re.compile(rb'<w\b[^>]*>([^<]*)</w>');paths=[];seen_docs=C.defaultdict(list);masks={};independent={};ctr=C.Counter();z=zipfile.ZipFile(B/'edition.zip');docnames=sorted(n for n in z.namelist() if re.fullmatch(r'download/Texts/[^/]+/[^/]+/[^/]+\.xml',n))
for ix,doc in enumerate(docnames):
 data=z.read(doc);freq=C.Counter(w for x in WWW.findall(data) if (w:=x.strip().lower()) in vocab);by=[[],[]]
 for w,n in freq.items():
  if w in cs and inv[w].get(n):by[cs[w]].append((len(inv[w][n]),w,n))
 pids=[];groups=[]
 for panel in by:
  panel.sort();controls=panel[:18]
  if len(controls)<12:continue
  matched=set(inv[controls[0][1]][controls[0][2]])
  for _,w,n in controls[1:]:matched.intersection_update(inv[w][n])
  if len(matched)==1:pids.append(next(iter(matched)));groups.append([(w.decode(),n) for _,w,n in controls])
 if len(pids)==2:independent[doc]=pids
 if len(pids)!=2 or pids[0]!=pids[1]:continue
 key=pids[0]
 if doc in known and known[doc]!=key:raise ValueError(('disagreement with prior independently proved ID',doc,key,known[doc]))
 seen_docs[key].append(doc);masks[doc]=hashlib.sha256(json.dumps(groups,separators=(',',':')).encode()).hexdigest();ctr['matched_before_collision_gates']+=1
 if ix%1000==0:print('indexing',ix,flush=True)
BOTH={};drop=0
for d,ds in seen_docs.items():
 if len(ds)>1:drop+=len(ds);continue
 BOTH[ds[0]]=d
# All accepted pairs are mutually unique in both editions. Report congruence with separate pre-existing stronger function-word/census paths.
overlap=set(known)&set(BOTH);assert all(known[q]==BOTH[q] for q in overlap)
# Negative validation: rotate right panel document assignments. Match must fail except possible repeated target proxies already removed.
valid=[d for d in docnames if d in BOTH];assert all(BOTH[a]!=BOTH[b] for a,b in zip(valid,valid[1:]+valid[:1]))
registry=sorted((doc,d,masks[doc]) for doc,d in BOTH.items());(out.parent/'r78-bnc-new-document-links.PRIVATE.gz').write_bytes(gzip.compress(json.dumps(registry,separators=(',',':')).encode(),mtime=0))
print('first pass',len(docnames),len(BOTH),len(overlap),drop,round(time.monotonic()-s,2),flush=True)
# Combine legacy-verified 674 doc links with new links without double-counting. All exact-target checks are still independent and per word.
allmap=dict(known);allmap.update(BOTH);unique=C.Counter(allmap.values());allmap={doc:d for doc,d in allmap.items() if unique[d]==1 and d not in duplicates}
SS=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S);WW=re.compile(rb'<w\b([^>]*)>([^<]*)</w>');AT=re.compile(rb'([a-zA-Z5]+)="([^"]*)"');fast=re.compile(rb'>\s*(?:'+b'|'.join(sorted(forms))+rb')\s*</w>',re.I);c=C.Counter();qs=C.defaultdict(list)
for ix,(doc,d) in enumerate(sorted(allmap.items())):
 data=z.read(doc);ds=hh(data).hex();matches=C.defaultdict(list)
 if not fast.search(data):continue
 for m in SS.finditer(data):
  if not fast.search(m[0]):continue
  toks=list(WW.finditer(m[0]));ws=[html.unescape(v[2].decode()).strip() for v in toks]
  for j,w in enumerate(ws):
   ww=w.lower().encode()
   if ww not in forms or d not in legacy[ww]:continue
   at=dict(AT.findall(toks[j][1]));matches[ww].append((m[1].decode(),j+1,at,ws[max(0,j-10):j]+['<'+w+'>']+ws[j+1:j+11]))
 for w,rs in matches.items():
  n,row=legacy[w][d]
  if n!=len(rs):continue
  for sn,ix2,at,txt in rs:
   pn=at.get(b'pos',b'').decode().upper();base=forms[w];tag=at.get(b'c5',b'')
   if at.get(b'hw',b'').decode()!=base or pn not in ('SUBST','VERB','ADJ') or b'-' in tag or tag==b'NP0':continue
   k=base+'/'+pn;addr=[doc,ds,sn,ix2,row];ra=int.from_bytes(hh(json.dumps(['R78-BNC',k,*addr],separators=(',',':')).encode()),'big');q=qs[k];c[k]+=1
   if len(q)>=96 and q[0][0]>=-ra:continue
   v=(-ra,addr,' '.join(txt))
   if len(q)<96:heapq.heappush(q,v)
   else:heapq.heapreplace(q,v)
o=dict(N=95796123,pins=pins,all_xml_docs=len(docnames),old_count=674,new_count=len(BOTH),validated_overlap=len(overlap),discordant_on_overlap=0,allmap=len(allmap),collision_drop=drop,control_panels=2,max_evidence_control_terms_per_panel=18,min_evidence_control_terms_per_panel=12,ledger_sha=sha(out.parent/'r78-bnc-new-document-links.PRIVATE.gz'),hits={k:{'M':c[k],'sample':[[i,*a,s] for i,(_,a,s) in enumerate(sorted(q,reverse=True))]} for k,q in qs.items()})
out.write_text(json.dumps(o,ensure_ascii=False));print('matched',len(allmap),'Msex',c['sex/SUBST'],'Msyll',c['syllable/SUBST'],'Meagle',c['eagle/SUBST'],'elapsed',round(time.monotonic()-s,2),flush=True)
