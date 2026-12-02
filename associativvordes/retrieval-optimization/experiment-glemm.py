#!/usr/bin/env python3
"""Development GLeMM: source stem and bounded structural route alternatives, not graph-component flooding."""
import bz2, collections as C, gzip, hashlib, json, pathlib, sys, time, unicodedata as U, zipfile
archive,native,ref,seedfile,out=map(pathlib.Path,sys.argv[1:6])
out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
NATIVE='cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220'
REF='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
def require(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(x):return U.normalize('NFC',x)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
def norm(w):
    w=''.join(RU.get(c,c) for c in nfc(w.strip().lower()))
    return ' '.join(nfc(''.join(c for c in U.normalize('NFD',w.replace('ß','ss')) if not 0x300<=ord(c)<=0x36f)).split())
require(norm('Щёлкать')=='shchjolkat','normalizer control')
require(sha(archive)==PIN,'GLeMM exact archive')
require(sha(native)==NATIVE,'native experiment')
require(sha(ref)==REF,'reference archive')
with zipfile.ZipFile(native) as z:
    def entry(n):
        names=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];require(len(names)==1,'native entry');return names[0]
    prior=json.loads(z.read(entry('receipt.json')));require(prior['split']=='development' and not prior['control_opened'],'scope')
    queries=sorted(prior['query_stats']);Q={q:1<<i for i,q in enumerate(queries)}
    graph=C.defaultdict(int)
    with z.open(entry('graph-routes.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for b in stream:
            x=json.loads(b)
            if 'word' in x and x['channel'] in ('native_exact_graph','native_ancestor_expansion'):graph[x['language'],nfc(x['word'])]|=Q[x['query']]
seeds=json.loads(seedfile.read_text())['seeds']
fixed=C.defaultdict(int);formal=C.defaultdict(int)
for q,ch,l,w,proof in seeds:
    if q not in Q or not w or l and l not in LANG.values():continue
    fixed[l,nfc(w)]|=Q[q]
    s=norm(w)
    if s:formal[l,s]|=Q[q]
def lookup(tab,l,w):return tab.get((l,w),0)|tab.get(('',w),0)
def records(z,a):
    with z.open(a['path']) as f,bz2.BZ2File(f) as stream:
        h=stream.readline().rstrip(b'\r\n').split(b'\t')
        require(h[:7]==[b'lemma1',b'cat1',b'lemma2',b'cat2',b'stem',b'exponent1',b'exponent2'],'GLeMM schema')
        for line,raw in enumerate(stream,2):
            c=raw.rstrip(b'\r\n').decode('utf8').split('\t');require(len(c)==len(h),'source row width')
            yield line,raw,[nfc(x) for x in c]
def exact_masks(l,x):
    w,p,v,p2,s=x[:5]
    return (lookup(fixed,l,w)|lookup(fixed,l,v)|lookup(fixed,l,s),graph.get((l,w),0)|graph.get((l,v),0),lookup(formal,l,norm(s)) if s else 0)
counts={};proposals={};paircount=C.Counter();names=['glemm_exact_seed','glemm_native_endpoint','glemm_normalized_stem','glemm_shared_native_stem']
with zipfile.ZipFile(archive) as z:
    lock=json.loads(z.read('source-lock.json'));files=sorted(lock['artifacts'],key=lambda x:x['id']);require(len(files)==12,'12 sources')
    for l in LANG.values():
        entries=[a for a in files if LANG[a['language']]==l];require(len(entries)==2,'two files per language')
        stem_masks=C.defaultdict(int);routemap=C.defaultdict(lambda:[0]*4);inventory=set();sources={}
        # Discover exact native stems reachable from independently generated source-native seeds.
        for a in entries:
            b=z.read(a['path']);require(len(b)==a['bytes'] and hashlib.sha256(b).hexdigest()==a['sha256'],'source file pin')
            n=0
            for line,raw,x in records(z,a):
                n+=1;w,p,v,p2,s=x[:5]
                if w:inventory.add(w)
                if v:inventory.add(v)
                e,g,f=exact_masks(l,x)
                if s and (e or g):stem_masks[s]|=e|g
            sources[a['id']]=n
        # Read each exact source once more for the new retrieval experiment, not a full index rebuild.
        with gzip.open(out/(l+'-glemm-routes.jsonl.gz'),'wt',encoding='utf8') as log:
            nr=0
            for a in entries:
                for line,raw,x in records(z,a):
                    w,p,v,p2,s=x[:5];e,g,f=exact_masks(l,x);shared=stem_masks.get(s,0) if s else 0
                    ms=(e,g,f,shared)
                    if not any(ms):continue
                    nr+=1
                    for k in (w,v):
                        if k:
                            for i,m in enumerate(ms):routemap[k][i]|=m
                    log.write(js(dict(language=l,source=a['id'],line=line,raw_sha256=hashlib.sha256(raw).hexdigest(),native_fields=x,masks=[hex(m) for m in ms]))+'\n')
        counts[l]=dict(source_rows=sources,routed_rows=nr,distinct_carrier_spellings=len(inventory),routed_spellings=len(routemap),seeded_stems=len(stem_masks))
        # Save complete proposal tables with no top-k or arbitrary number cutoff.
        with gzip.open(out/(l+'-glemm-proposals.jsonl.gz'),'wt',encoding='utf8') as f:
            for w,ms in sorted(routemap.items()):
                for c,m in zip(names,ms):paircount[c]+=m.bit_count()
                f.write(js(dict(language=l,word=w,masks=[hex(m) for m in ms]))+'\n')
        proposals[l]=(routemap,inventory)
        print(l,js(counts[l]),flush=True)
require(sum(sum(v['source_rows'].values()) for v in counts.values())==2802615,'GLeMM census')
# Only now open development evaluation records.
with zipfile.ZipFile(ref) as z:
    p='projections/development/';b=z.read(p+'families.jsonl');require(hashlib.sha256(b).hexdigest()==json.loads(z.read(p+'SHA256SUMS.json'))['families.jsonl'],'family metadata')
    family={x['id']:x['element_id'] for x in map(json.loads,b.splitlines())}
with zipfile.ZipFile(native) as z:rr=[json.loads(b) for b in z.read(entry('development-experiment-rows.jsonl')).splitlines()]
require(len(rr)==7108,'development census')
channels=C.Counter();states=C.Counter();bylang=C.defaultdict(C.Counter)
with (out/'development-glemm-rows.jsonl').open('w',encoding='utf8') as f:
    for r in rr:
        q,l,w=family[r['family']],r['language'],nfc(r['word']);bit=Q[q];rm,inv=proposals[l]
        ms=rm.get(w,[0]*4);new={c for c,m in zip(names,ms) if bit&m};old=set(r['channels']);h=old|new
        for c in h:channels[c]+=1;bylang[l][c]+=1
        bylang[l]['records']+=1
        if h:bylang[l]['union']+=1
        state='previously_found' if old else 'new_glemm' if new else 'carrier_without_family_route' if w in inv else 'no_exact_glemm_carrier'
        states[state]+=1
        f.write(js(dict(**r,glemm_channels=sorted(new),glemm_exact_carrier=w in inv,state=state))+'\n')
union=states['previously_found']+states['new_glemm']
receipt=dict(schema='retrieval-opt-development-glemm/1',source_sha256=PIN,native_sha256=NATIVE,reference_sha256=REF,seed_sha256=sha(seedfile),query_ids=queries,split='development',control_opened=False,counts=counts,candidate_pairs=dict(paircount),channels=dict(channels),states=dict(states),by_language=bylang,union_exact=union,union_coverage=union/7108,new_memberships=0,stage64_complete=False,production_changed=False,seconds=time.monotonic()-t,policy='Explicit stem and endpoint routes only; unrestricted connected components deliberately not propagated; source-native relation not equivalent to historical proof or sense identity.')
(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('GLEMM',js({k:receipt[k] for k in ('candidate_pairs','channels','states','union_exact','union_coverage','seconds')}),flush=True)
