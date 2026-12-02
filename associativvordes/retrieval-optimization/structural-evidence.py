#!/usr/bin/env python3
"""Replay existing stage64 exact-preservation rule on the new query-specific routes only."""
import collections as C,csv,gzip,hashlib,io,json,pathlib,sys,time,unicodedata as U,zipfile
source,native,seeds,out=map(pathlib.Path,sys.argv[1:5]);out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
PIN='fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518'
NPIN='cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220'
LANG={'en','de','es','fr','it','ru'}
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(x):return U.normalize('NFC',x)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def entry(z,n):
    ns=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];need(len(ns)==1,'entry '+n);return ns[0]
def read_native(z,n):
    pins={'etymdb_values.csv':'cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','etymdb_links_index.csv':'eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d','etymdb_links_info.csv':'d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10'}
    b=z.read(entry(z,n));need(hashlib.sha256(b).hexdigest()==pins[n],'native file '+n);return b
need(sha(source)==PIN and sha(native)==NPIN,'archive pins')
# Reuse the actual previously tested structural rule. No added phonetic substitutions.
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scaling-stage-6.4'))
from transparent_paths import form_test,controls
tested=controls()
starts=C.defaultdict(lambda:C.defaultdict(list));edges=C.defaultdict(set);needed=set();rel_ids=set()
with zipfile.ZipFile(native) as z:
    receipt=json.loads(z.read(entry(z,'receipt.json')));dev=set(receipt['query_stats'])
    seedlist=[x for x in json.loads(seeds.read_text())['seeds'] if x[0] in dev and x[3]]
    with z.open(entry(z,'seed-and-form-routes.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for b in stream:
            x=json.loads(b)
            if x['channel']!='native_exact_seed':continue
            q,i,node=x['query'],x['seed'],x['node'];need(seedlist[i][0]==q,'seed identity')
            starts[q][node].append(i);needed.add(node)
    with z.open(entry(z,'graph-routes.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for b in stream:
            x=json.loads(b)
            if x['channel']!='native_exact_graph' or 'edge' not in x:continue
            a,c,j,k,r=x['edge'];edges[x['query']].add((a,c,j,k,r));needed.update((a,c));rel_ids.add(j)
with zipfile.ZipFile(source) as z:
    groups={int(x[0]):list(map(int,x[1:])) for x in csv.reader(io.StringIO(read_native(z,'etymdb_links_index.csv').decode()),delimiter='\t',quoting=csv.QUOTE_NONE)}
    rel={}
    for j,b in enumerate(read_native(z,'etymdb_links_info.csv').splitlines(keepends=True),1):
        if j not in rel_ids:continue
        k,c,r=b.rstrip(b'\r\n').decode().split('\t');c,r=int(c),int(r);pp=groups.get(r,[r])
        rel[j]=(k,c,r,pp,hashlib.sha256(b).hexdigest());needed.update(pp);needed.add(c)
    need(set(rel)==rel_ids,'source relation locators')
    nodes={};identities=C.Counter();seedwords=set((s[2],nfc(s[3])) for s in seedlist if s[2])
    for n,b in enumerate(read_native(z,'etymdb_values.csv').splitlines(keepends=True),1):
        x=b.rstrip(b'\r\n').decode().split('\t');i=int(x[0]);l,w=x[1],nfc(x[3])
        if (l,w) in seedwords:identities[l,w]+=1
        if i in needed:nodes[i]=(l,w,n,hashlib.sha256(b).hexdigest(),x[4:])
    need(set(nodes)==needed,'source node locators')
good={};stats=C.Counter()
for j,(k,c,r,ps,h) in rel.items():
    flag=form_test(k,nodes[c][:2],[(p,*nodes[p][:2]) for p in ps])
    if flag:good[j]=(flag,c,ps);stats[flag]+=1
    else:stats['not_exact_structural_proof']+=1
# Persist actual complete parent lists, row hashes, source IDs.
with gzip.open(out/'structural-relations.jsonl.gz','wt',encoding='utf8') as f:
    for j,(k,c,r,ps,h) in sorted(rel.items()):
        f.write(js(dict(line=j,kind=k,child=c,raw_parent=r,parents=ps,source_sha256=h,structural_rule=good[j][0] if j in good else None,
                        parent_records=[dict(id=p,language=nodes[p][0],word=nodes[p][1],line=nodes[p][2],raw_sha256=nodes[p][3]) for p in ps],
                        child_record=dict(id=c,language=nodes[c][0],word=nodes[c][1],line=nodes[c][2],raw_sha256=nodes[c][3])))+'\n')
pathcounts=C.Counter();byq={}
with gzip.open(out/'structural-paths.jsonl.gz','wt',encoding='utf8') as f:
    for q in sorted(dev):
        adj=C.defaultdict(list)
        for a,c,j,k,r in sorted(edges[q]):
            rk,rc,rr,ps,h=rel[j];need((k,c,r)==(rk,rc,rr) and a in ps,'route source edge')
            if j in good:adj[a].append((c,j,good[j][0]))
        counts=C.Counter()
        for a,ids in sorted(starts[q].items()):
            # A qualified prior donor is still not automatically a verified normative source sense.
            sl=[i for i in ids if seedlist[i][1] in ('reviewed_ancestor','reviewed_national_form_query') and seedlist[i][2]==nodes[a][0] and identities[nodes[a][:2]]==1]
            kind='reviewed_seed_unique_native_spelling' if sl else 'unverified_anchor_scope'
            witness={a:None};todo=C.deque([a])
            while todo:
                p=todo.popleft()
                for c,j,k in adj[p]:
                    if c not in witness:witness[c]=(p,j);todo.append(c)
            # Preserve every first formation event separately; never count later derivation as new first event.
            seen={(a,None)};queue=C.deque([(a,None)])
            while queue:
                p,event=queue.popleft()
                for c,j,k in adj[p]:
                    first=event if event is not None or k=='exact_transport' else (j,p)
                    if (c,first) not in seen:seen.add((c,first));queue.append((c,first))
            events=C.defaultdict(set);transport=set()
            for b,e in seen:
                if e is None:transport.add(b)
                else:events[b].add(e)
            for b in sorted(witness):
                if b==a or nodes[b][0] not in LANG:continue
                cur=b;steps=[]
                while cur!=a:
                    p,j=witness[cur];need(j in good and cur==good[j][1] and p in good[j][2],'witness continuity');steps.append([p,j,cur]);cur=p
                steps.reverse()
                f.write(js(dict(query=q,anchor=a,seed_indices=ids,reviewed_seed_indices=sl,anchor_status=kind,language=nodes[b][0],word=nodes[b][1],native_node=b,source_line=nodes[b][2],source_sha256=nodes[b][3],steps=steps,first_formation_options=sorted(events[b]),transport_only_possible=b in transport,canonical_membership=False))+'\n')
                counts[kind]+=1
        pathcounts.update(counts);byq[q]=dict(counts)
receipt=dict(schema='retrieval-opt-structural-paths/1',source_sha256=PIN,native_experiment_sha256=NPIN,seed_sha256=sha(seeds),split='development',control_opened=False,rule='exact stage64 transparent_paths.form_test, unchanged',rule_controls=tested,native_relations_checked=len(rel),structural_relations=dict(stats),source_path_counts=dict(pathcounts),by_query=byq,source_scope='query-specific native exact routes only',new_memberships=0,production_changed=False,stage64_complete=False,seconds=time.monotonic()-t)
(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('STRUCTURAL',js({k:receipt[k] for k in ('native_relations_checked','structural_relations','source_path_counts','rule_controls','seconds')}),flush=True)
