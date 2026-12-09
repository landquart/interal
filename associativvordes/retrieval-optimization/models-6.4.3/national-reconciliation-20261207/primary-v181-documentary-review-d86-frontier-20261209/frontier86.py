"""Read-only exact pending-scope and registry blocker audit; never prunes or writes the index."""
import collections, gzip, hashlib, json, pathlib, sqlite3, sys
import validator as v

db, queue, d1, d2, extension, pointer, frontier, output = sys.argv[1:]
def sha(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
c=sqlite3.connect(pathlib.Path(db).as_uri()+'?mode=ro&immutable=1',uri=True)
q={v.indexkey(x):x for x in v.load(queue)}
assert len(q)==551
resolved=v.load(d1)+[x for x in v.load(d2) if x['research_status']=='documented_model_reference']+v.load(extension)
keys=[v.indexkey(x) for x in resolved]
assert len(keys)==len(set(keys)) and set(keys)<=q.keys()
remain=q.keys()-set(keys)
mapped={v.indexkey(x):x for x in v.load(pointer)}
archive={v.indexkey(x):x for x in v.load(frontier)}
assert mapped.keys()==remain and remain<=archive.keys()
registry={}
for x in q.values():
    k=x['family'],x['language']
    if k not in registry:
        registry[k]=[{'id':i,'payload_sha256':v.sha(b.encode())}
            for i,b in c.execute('SELECT id,payload FROM model WHERE family=? AND language=? ORDER BY id',k)]
rows=[]
for k in sorted(remain):
    x=q[k]; p=mapped[k]; a=archive[k]
    row={**p,'archived_batch':a['batch'],'blocker_category':a['lane'],'dependency':a['dependency'],
        'model_authority_needed':a['lane']=='model_registry','registry_inventory_candidates_only':registry[(x['family'],x['language'])],
        'ipm_or_bound_transferred':False,'canonical_changes':False}
    rows.append(row)
groups=collections.defaultdict(list)
for row in rows:
    if row['model_authority_needed']:
        groups[(row['language'],row['family'],row['archived_batch'])].append(row)
out=pathlib.Path(output);out.mkdir(exist_ok=True)
def write(name,obj):
    data=(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
    if name.endswith('.gz'): data=gzip.compress(data,mtime=0)
    (out/name).write_bytes(data); return v.sha(data)
a=write('frontier-snapshot.json.gz',rows)
b=write('model-authority-queue.json',[{'language':k[0],'family':k[1],'dependency_batch':k[2],
    'exact_keys':[v.indexkey(r) for r in rr],'pending_scope_count':len(rr),
    'next_action':'Accept only a new verified exact registry authority for this dependency, not a repeat of an attestation search.'}
    for k,rr in sorted(groups.items(),key=lambda z:(-len(z[1]),z[0]))])
receipt=dict(base_queue_sha256=sha(queue),baseline_registry_sha256=sha(db),ext_sha256=sha(extension),pointers_sha256=sha(pointer),
    frontier_snapshot_sha256=a,model_authority_queue_sha256=b, pending=len(remain),documented=len(keys),
    by_blocker=dict(collections.Counter(r['blocker_category'] for r in rows)),
    model_authority_groups=len(groups),model_authority_scopes=sum(map(len,groups.values())), canonical_changes=False,
    reason_no_bound='Inventory candidates are not admissible model assignments. No frequency bound was transferred from a lexical homograph.')
write('frontier-receipt.json',receipt)
print(receipt)
