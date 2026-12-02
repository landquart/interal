#!/usr/bin/env python3
"""Independent candidate search experiments on pinned EtymDB, evaluated only on development.
No old-stage rebuild, no reference words used for candidate generation, no membership changes."""
import collections as C, csv, gzip, hashlib, io, json, pathlib, sys, unicodedata, zipfile, time
source,ref,old,seedpath,out=map(pathlib.Path,sys.argv[1:6])
out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
LANG={'en','de','es','fr','it','ru'}
PINS={'etymdb_values.csv':'cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','etymdb_links_index.csv':'eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d','etymdb_links_info.csv':'d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10'}
def need(x,m):
    if not x: raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(x):return unicodedata.normalize('NFC',x)
def fold(x):return nfc(x).casefold()
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def save(n,x):(out/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def rows(z,p):return (json.loads(x) for x in z.read(p).splitlines() if x.strip())
need(sha(source)=='fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','native archive pin')
need(sha(ref)=='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','reference pin')
need(sha(old)=='5484f94439bc72b22893045e387abab247332bfc90d4e3fcfbfcefb1f53f219b','legacy diagnostic pin')
# Only element metadata is opened before generation; no reference memberships/derivatives.
with zipfile.ZipFile(ref) as z:
    p='projections/development/'
    ledger=json.loads(z.read(p+'SHA256SUMS.json'))
    f='elements.jsonl';need(hashlib.sha256(z.read(p+f)).hexdigest()==ledger[f],'development metadata pin')
    dev={x['id'] for x in rows(z,p+f)}
data=json.loads(seedpath.read_text()); seeds=[x for x in data['seeds'] if x[0] in dev and x[3]]
query={x[0]:x for x in data['queries'] if x[0] in dev}
need(dev<=set(query),'missing development query metadata')
exact=C.defaultdict(list); normalized=C.defaultdict(list)
for i,(q,ch,l,w,proof) in enumerate(seeds):
    exact[nfc(w)].append(i);normalized[fold(w)].append(i)
# Distance-one complete-form anchor lookup: delete signatures are only a search accelerator.
def signatures(s):return {s[:i]+s[i+1:] for i in range(len(s))}
deletes=C.defaultdict(set)
for s in normalized:
    for sig in signatures(s):deletes[sig].add(s)
def edit_one(a,b):
    if a==b:return False
    if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))==1
    if len(a)>len(b):a,b=b,a
    if len(b)!=len(a)+1:return False
    i=0
    while i<len(a) and a[i]==b[i]:i+=1
    return a[i:]==b[i+1:]
# A trie enumerates every contiguous literal match, including overlapping patterns.
trie={}
for s in normalized:
    if not s:continue
    node=trie
    for ch in s:node=node.setdefault(ch,{})
    node.setdefault('',[]).append(s)
def substrings(s):
    for i in range(len(s)):
        node=trie
        for j in range(i,len(s)):
            node=node.get(s[j])
            if node is None:break
            for form in node.get('',[]):yield i,j+1,form
def allowed(i,l):
    return not seeds[i][2] or seeds[i][2]==l
# Open the already locked source files, without rebuilding the 233933-unit catalogue.
with zipfile.ZipFile(source) as z:
    files={}
    for n,h in PINS.items():
        names=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n]
        need(len(names)==1,'native archive entry '+n)
        dest=out.parent/n
        with z.open(names[0]) as a,dest.open('wb') as b:
            while chunk:=a.read(1024*1024):b.write(chunk)
        need(sha(dest)==h,'native file pin '+n);files[n]=dest
def csvrows(n):
    with files[n].open(encoding='utf8',newline='') as f:yield from csv.reader(f,delimiter='\t',quoting=csv.QUOTE_NONE)
groups={int(x[0]):list(map(int,x[1:])) for x in csvrows('etymdb_links_index.csv')}
need(len(groups)==79711,'native relation groups')
children=C.defaultdict(list);parents=C.defaultdict(list);edgecount=0
for j,(kind,child,rawparent) in enumerate(csvrows('etymdb_links_info.csv'),1):
    c,r=int(child),int(rawparent)
    for p in groups.get(r,[r]):
        children[p].append((c,j,kind,r));parents[c].append((p,j,kind,r));edgecount+=1
need(j==724906,'native relation count')
nodes={};starts=C.defaultdict(set);fuzzy=C.defaultdict(set);form_count=C.Counter()
# Keep all routes, not only spellings found in the development reference.
with gzip.open(out/'seed-and-form-routes.jsonl.gz','wt',encoding='utf8') as log:
    def emit(x):log.write(js(x)+'\n')
    for line,row in enumerate(csvrows('etymdb_values.csv'),1):
        a,l,w=int(row[0]),row[1],nfc(row[3]);need(a not in nodes,'native ID')
        nodes[a]=(l,w,line)
        for i in exact.get(w,()):
            if allowed(i,l):
                q=seeds[i][0];starts[q].add(a);emit(dict(query=q,channel='native_exact_seed',seed=i,node=a,line=line))
        fw=fold(w)
        if l in LANG:
            for lo,hi,s in substrings(fw):
                for i in normalized[s]:
                    if not allowed(i,l):continue
                    q=seeds[i][0];form_count[q]+=1
                    emit(dict(query=q,channel='literal_form_candidate',seed=i,node=a,line=line,offset=lo,end=hi,language=l,word=w))
        if a in children:
            # Approximation is a separate, explicitly experimental candidate channel.
            # No search limit or arbitrary top-k; never equate a fuzzy spelling with proof.
            possible=set(deletes.get(fw,()))
            for sig in signatures(fw):
                if sig in normalized:possible.add(sig)
                possible.update(deletes.get(sig,()))
            for s in sorted(possible):
                if not edit_one(s,fw):continue
                for i in normalized[s]:
                    if allowed(i,l):
                        q=seeds[i][0];fuzzy[q].add(a);emit(dict(query=q,channel='native_anchor_edit1',seed=i,node=a,line=line))
need(line==1885106,'native value census')
need(all(x in nodes for x in children) and all(x in nodes for x in parents),'native endpoints')
print('native inventory',line,edgecount,'development queries',len(dev),'formal routes',sum(form_count.values()),flush=True)
# Source-native directed closure. Reverse traversal is limited by documented relation type,
# not a depth/fan-out cap. Compound and cognate rows do not establish an ancestor.
def closure(start,graph,types=None):
    seen=set(start);todo=C.deque(sorted(start));edges=set()
    while todo:
        a=todo.popleft()
        for b,j,k,r in graph.get(a,()):
            if types is not None and k not in types:continue
            edges.add((a,b,j,k,r))
            if b not in seen:seen.add(b);todo.append(b)
    return seen,edges
stats={};ancestral={'inh','bor','der','der(p)','der(s)'}
with gzip.open(out/'graph-routes.jsonl.gz','wt',encoding='utf8') as log:
    for q in sorted(dev):
        direct,e1=closure(starts[q],children)
        ancestors,e2=closure(starts[q],parents,ancestral)
        expanded,e3=closure(ancestors,children)
        approx,e4=closure(fuzzy[q],children)
        result={}
        for ch,seen,edges in [('native_exact_graph',direct,e1),('native_ancestor_upstream',ancestors,e2),('native_ancestor_expansion',expanded,e3),('native_edit1_expansion',approx,e4)]:
            for a in sorted(seen):
                l,w,line=nodes[a]
                if l in LANG:log.write(js(dict(query=q,channel=ch,node=a,line=line,language=l,word=w))+'\n')
            for a,b,j,k,r in sorted(edges):
                log.write(js(dict(query=q,channel=ch,edge=[a,b,j,k,r],orientation='child_to_parent' if ch=='native_ancestor_upstream' else 'parent_to_child'))+'\n')
            result[ch]={'nodes':len(seen),'control_nodes':sum(nodes[x][0] in LANG for x in seen),'source_edges':len(edges)}
        stats[q]={'exact_seeds':len(starts[q]),'fuzzy_seeds':len(fuzzy[q]),'formal_routes':form_count[q],'graph_channels':result}
        need(direct<=expanded,'lost exact nodes')
        print('query',q,'direct',len(direct),'expanded',len(expanded),'edit1',len(approx),flush=True)
# Generation is finished. Only now read the immutable development diagnostic rows.
with zipfile.ZipFile(old) as z:
    names=[x for x in z.namelist() if x.rsplit('/',1)[-1]=='development-v5-diagnostics.jsonl'];need(len(names)==1,'development diagnostic file')
    rr=[json.loads(x) for x in z.read(names[0]).splitlines()]
records=[r for r in rr if r['query'] is not None]
need(len(records)==7108 and len({r['id'] for r in records})==7108,'development scope census')
target=C.defaultdict(list)
for r in records:target[r['query'],r['language'],nfc(r['word'])].append(r['id'])
hits=C.defaultdict(set)
for fn in ['graph-routes.jsonl.gz','seed-and-form-routes.jsonl.gz']:
    with gzip.open(out/fn,'rt',encoding='utf8') as f:
        for raw in f:
            x=json.loads(raw)
            if 'word' not in x:continue
            for i in target.get((x['query'],x['language'],x['word']),()):hits[i].add(x['channel'])
channels=C.Counter();patterns=C.Counter();bylang=C.defaultdict(C.Counter);byfam=C.defaultdict(C.Counter)
with (out/'development-experiment-rows.jsonl').open('w',encoding='utf8') as f:
    for r in records:
        h=set(hits[r['id']])
        if r['state']=='family_exact':h.add('v5_exact')
        for c in h:channels[c]+=1;bylang[r['language']][c]+=1;byfam[r['family']][c]+=1
        patterns['|'.join(sorted(h)) or 'not_found']+=1
        bylang[r['language']]['records']+=1;byfam[r['family']]['records']+=1
        if h:bylang[r['language']]['union']+=1;byfam[r['family']]['union']+=1
        f.write(js(dict(id=r['id'],family=r['family'],language=r['language'],word=r['word'],channels=sorted(h),v5_state=r['state']))+'\n')
union=len(records)-patterns['not_found']
receipt=dict(schema='retrieval-opt-development-native/1',source_sha256=sha(source),reference_sha256=sha(ref),v5_audit_sha256=sha(old),seed_sha256=sha(seedpath),split='development',control_opened=False,query_count=len(dev),reference_records=len(records),channels=dict(channels),union_exact=union,union_coverage=union/len(records),patterns=dict(patterns),by_language=bylang,by_family=byfam,query_stats=stats,baseline_v2_exact_count=931,baseline_v2_row_overlap=None,baseline_union_bounds=[max(931,union),min(len(records),931+union)],new_memberships=0,production_changed=False,stage64_complete=False,seconds=time.monotonic()-t,limitations=['Exact family-spelling hits are retrieval diagnostics, not membership recall.','Formal substring and edit-distance channels require independent etymological and non-deformation checks.','Prior v2 row-level databases unavailable in this run; actual incremental v2 intersection not computed.','Formal offsets are in casefolded forms.','Edit-one applies to whole historical anchor forms only, not arbitrary truncation of normative elements.'])
save('receipt.json',receipt)
print('EXPERIMENT',js({k:receipt[k] for k in ('channels','union_exact','union_coverage','baseline_union_bounds','seconds')}),flush=True)
