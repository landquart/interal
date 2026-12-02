#!/usr/bin/env python3
"""Targeted dictionary retrieval: exact evidence, formal/transliteration and explicit derived slots.
Immutable raw snapshots; no full catalogue rebuild or reference-word seeding."""
import collections as C, gzip, hashlib, json, pathlib, re, sys, time, unicodedata as U, zipfile
from functools import lru_cache
ru,de,native,seedfile,out=map(pathlib.Path,sys.argv[1:6])
out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
LANG={'de','en','es','fr','it','ru'}
PINS={'ru':('40d3760fca829ffbb94367a24372c89646295fa12fcc48263ac9e798052eb705','98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018),'de':('1cd22c632dbbb96742fa1e93370eb5717bb6c04acf0c63bde93693e5fba805b6','3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153)}
NATIVE='cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220'
def require(x,m):
    if not x: raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(x):return U.normalize('NFC',x)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def save(n,x):(out/n).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
# Exact port of the repository's existing search normalizer v4, retrieval only.
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
PUNCT=str.maketrans({**{x:"'" for x in "’‘‛ʼ`´"},**{x:'-' for x in '‐‑‒–—―−﹘﹣－'}})
def normalized(w):
    w=''.join(RU.get(c,c) for c in nfc(w.strip().lower()).translate(PUNCT))
    w=''.join(c for c in U.normalize('NFD',w.replace('ß','ss')) if not 0x300<=ord(c)<=0x36f)
    return ' '.join(nfc(w).split())
require(normalized('Щёлкать')=='shchjolkat','normalizer control')
require(normalized('Élévation')=='elevation' and normalized('Straße')=='strasse','normalizer control')
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scaling-stage-6.1'))
from historical_links import LANGMAP
require(sha(native)==NATIVE,'native experiment pin')
with zipfile.ZipFile(native) as z:
    def entry(n):
        names=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];require(len(names)==1,'native entry '+n);return names[0]
    prior=json.loads(z.read(entry('receipt.json')));require(prior['split']=='development' and not prior['control_opened'],'scope')
    queries=sorted(prior['query_stats']);Q={q:1<<i for i,q in enumerate(queries)}
    graph=C.defaultdict(int);native_inventory=C.defaultdict(set)
    # Use only qualified exact/ancestor routes as higher-evidence retrieval seeds;
    # broad literal and fuzzy native routes are not propagated as if proved.
    with z.open(entry('graph-routes.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for b in stream:
            x=json.loads(b)
            if 'word' in x and x['channel'] in ('native_exact_graph','native_ancestor_expansion'):
                graph[x['language'],nfc(x['word'])]|=Q[x['query']]
    # Read all native control word records from separate immutable source in the later audit,
    # not from a label-conditioned subset.
seeds=json.loads(seedfile.read_text())['seeds']
literal=C.defaultdict(int);qualified=C.defaultdict(int);unqualified=C.defaultdict(int)
for q,ch,l,w,proof in seeds:
    if q not in Q or not w:continue
    if l:qualified[l,nfc(w)]|=Q[q]
    else:unqualified[nfc(w)]|=Q[q]
    if not l or l in LANG:
        k=normalized(w)
        if k:literal[l,k]|=Q[q]
trie={}
for l,w in literal:
    node=trie
    for ch in w:node=node.setdefault(ch,{})
    node.setdefault('',set()).add(w)
@lru_cache(maxsize=200000)
def formal(l,w):
    s=normalized(w);m=0
    for i in range(len(s)):
        node=trie
        for c in s[i:]:
            node=node.get(c)
            if node is None:break
            for v in node.get('',()):m|=literal.get(('',v),0)|literal.get((l,v),0)
    return m
def unpack(ed,p):
    a,h,n=PINS[ed];require(sha(p)==a,'outer '+ed)
    with zipfile.ZipFile(p) as z:
        ns=[x for x in z.namelist() if x.endswith('.gz')];require(len(ns)==1,'gzip entry '+ed)
        dest=out.parent/(ed+'-locked.gz')
        with z.open(ns[0]) as src,dest.open('wb') as dst:
            while chunk:=src.read(1024*1024):dst.write(chunk)
        require(sha(dest)==h,'inner '+ed)
    return dest
def bits(m):return [q for q,i in Q.items() if m&i]
routes=C.defaultdict(lambda:[0,0,0,0,0])
inventory={l:set() for l in LANG};byed={};derived=[];source_counts=C.Counter()
for ed,p in [('de',de),('ru',ru)]:
    path=unpack(ed,p);stats=C.Counter()
    with gzip.open(out/(ed+'-source-routes.jsonl.gz'),'wt',encoding='utf8') as log,gzip.open(path,'rb') as f:
        for line,raw in enumerate(f,1):
            a=json.loads(raw);l=a.get('lang_code');word=a.get('word')
            if l not in LANG or not isinstance(word,str) or not word:continue
            w=nfc(word);inventory[l].add(w);stats['articles']+=1
            r=routes.get((l,w));m=formal(l,w);g=graph.get((l,w),0);exact=qualified.get((l,w),0)|unqualified.get(w,0)
            direct=0;donor_form=0;evidence=[]
            for slot,x in enumerate(a.get('etymology_links',[])):
                if not isinstance(x,list) or len(x)!=2 or not all(isinstance(s,str) for s in x):continue
                surf,target=x;page,sep,frag=target.partition('#')
                if not sep or not page or not frag:continue
                label=frag.strip();mm=re.search(r'\(([^()]*)\)\s*$',label);label=mm.group(1) if mm else label
                dl=LANGMAP.get(nfc(label.lower()))
                if dl is None:continue
                dm=df=0
                for v in {nfc(page),nfc(surf)}:
                    dm|=qualified.get((dl,v),0)|unqualified.get(v,0)|graph.get((dl,v),0)
                    df|=formal(dl,v)
                if dm or df:
                    evidence.append([slot,x,dl,hex(dm),hex(df)]);direct|=dm;donor_form|=df
            # Explicit same-language derived slots are kept separately from inflected forms.
            edges=[]
            for slot,x in enumerate(a.get('derived',[])):
                if not isinstance(x,dict) or not isinstance(x.get('word'),str) or not x['word'] or x.get('lang_code',l)!=l:continue
                v=nfc(x['word']);edges.append([slot,v,x])
            if m or g or exact or direct or donor_form or edges:
                h=hashlib.sha256(raw).hexdigest()
                if m or g or exact or direct or donor_form:
                    r=routes[l,w]
                    for i,b in enumerate((m,g|exact,direct,donor_form)):r[i]|=b
                    stats['routed_articles']+=1
                log.write(js(dict(edition=ed,line=line,language=l,word=w,pos=a.get('pos'),raw_sha256=h,form_mask=hex(m),native_mask=hex(g|exact),typed_link_mask=hex(direct),donor_form_mask=hex(donor_form),etymology_links=evidence,derived_slots=edges))+'\n')
                for slot,v,x in edges:derived.append((ed,line,l,w,v,slot,h))
    require(line==PINS[ed][2],'dictionary source count')
    stats['physical_rows']=line;byed[ed]=dict(stats);path.unlink()
    print(ed,dict(stats),flush=True)
# One-step explicitly documented derived relation proposals. Do not equate POS or sense.
with gzip.open(out/'derived-routes.jsonl.gz','wt',encoding='utf8') as log:
    for ed,line,l,w,v,slot,h in derived:
        a=routes.get((l,w),[0]*5);b=routes.get((l,v),[0]*5)
        # Do not let newly propagated proposals recursively contaminate this experiment.
        am=a[0]|a[1]|a[2]|a[3];bm=b[0]|b[1]|b[2]|b[3]
        if am:
            routes[l,v][4]|=am;log.write(js(dict(edition=ed,line=line,slot=slot,language=l,source=w,target=v,mask=hex(am),orientation='source_to_derived',raw_sha256=h))+'\n')
        if bm:
            routes[l,w][4]|=bm;log.write(js(dict(edition=ed,line=line,slot=slot,language=l,source=v,target=w,mask=hex(bm),orientation='derived_to_source_candidate',raw_sha256=h))+'\n')
# Complete channel candidate counts, distinct family/language/spelling, not precision.
names=['dictionary_form','dictionary_native_seed','dictionary_typed_link','dictionary_donor_form','dictionary_derived']
paircounts=C.Counter()
with gzip.open(out/'dictionary-proposals.jsonl.gz','wt',encoding='utf8') as f:
    for (l,w),ms in sorted(routes.items()):
        for c,m in zip(names,ms):paircounts[c]+=m.bit_count()
        f.write(js(dict(language=l,word=w,masks=[hex(m) for m in ms]))+'\n')
# Open archived development labels ONLY after candidate generation.
with zipfile.ZipFile(native) as z:
    rr=[json.loads(b) for b in z.read(entry('development-experiment-rows.jsonl')).splitlines()]
require(len(rr)==7108,'development census')
channels=C.Counter();states=C.Counter();bylang=C.defaultdict(C.Counter);byfam=C.defaultdict(C.Counter)
with (out/'development-dictionary-rows.jsonl').open('w',encoding='utf8') as f:
    # Query identity is taken from the independent existing family-to-element mapping.
    # Previous native output retains family id; map only exact archive metadata convention.
    # All archive family IDs must be mapped from separately pinned development metadata.
    mapping=json.loads((out.parent/'family-query-map.json').read_text())
    for r in rr:
        q=mapping[r['family']];l,w=r['language'],nfc(r['word']);bit=Q[q]
        old=set(r['channels']);ms=routes.get((l,w),[0]*5)
        new={c for c,m in zip(names,ms) if m&bit};h=old|new
        present=w in inventory[l]
        for c in h:channels[c]+=1;bylang[l][c]+=1;byfam[r['family']][c]+=1
        bylang[l]['records']+=1;byfam[r['family']]['records']+=1
        if h:bylang[l]['union']+=1;byfam[r['family']]['union']+=1
        if old:state='previously_found'
        elif new:state='new_dictionary_route'
        elif present:state='dictionary_carrier_without_family_route'
        else:state='no_exact_dictionary_carrier'
        states[state]+=1
        f.write(js(dict(**r,channels_before=sorted(old),dictionary_channels=sorted(new),union_channels=sorted(h),dictionary_exact_carrier=present,state=state))+'\n')
union=states['previously_found']+states['new_dictionary_route']
receipt=dict(schema='retrieval-opt-development-dictionary/1',source_pins=PINS,native_experiment_pin=NATIVE,seed_sha256=sha(seedfile),query_ids=queries,split='development',control_opened=False,source_counts=byed,distinct_dictionary_carriers={l:len(v) for l,v in inventory.items()},candidate_pairs=dict(paircounts),derived_slots=len(derived),channels=dict(channels),states=dict(states),by_language=bylang,by_family=byfam,union_exact=union,union_coverage=union/7108,baseline_v2_exact_count=931,baseline_v2_row_overlap=None,new_memberships=0,production_changed=False,stage64_complete=False,seconds=time.monotonic()-t)
save('receipt.json',receipt)
print('DICTIONARY',js({k:receipt[k] for k in ('candidate_pairs','channels','states','union_exact','union_coverage','seconds')}),flush=True)
