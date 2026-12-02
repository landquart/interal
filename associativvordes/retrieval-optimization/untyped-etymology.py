#!/usr/bin/env python3
"""Source-only untyped etymology-link retrieval; reopen plural etymology_texts for the unresolved worklist.
Link occurrence is a candidate route, never proof of direction, non-deformation or identity."""
import collections as C,gzip,hashlib,json,pathlib,re,sys,time,unicodedata as U,zipfile
from functools import lru_cache
root,out,seedfile=map(pathlib.Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
LOCK={'unresolved':'d61d97629ef97aed5dc2bdd6a96671357bd150078a7b51d8319e4bd92c413d1c','integrated':'d5032cfec65733ac6fcdecb0a9ce1b476e8228ee2e49a8500d35e1c79cea0f3d','reference':'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','de':'1cd22c632dbbb96742fa1e93370eb5717bb6c04acf0c63bde93693e5fba805b6','ru':'40d3760fca829ffbb94367a24372c89646295fa12fcc48263ac9e798052eb705'}
PINS={'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153),'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018)}
LANG={'en','de','fr','es','it','ru'}
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(x):return U.normalize('NFC',x)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def entry(z,n):
    ns=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];need(len(ns)==1,'entry '+n);return ns[0]
for k,v in LOCK.items():need(sha(root/(k+'.zip'))==v,'archive pin '+k)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scaling-stage-6.1'))
from historical_links import LANGMAP
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
PUNCT=str.maketrans({**{x:"'" for x in "’‘‛ʼ`´"},**{x:'-' for x in '‐‑‒–—―−﹘﹣－'}})
def norm(w):
    w=''.join(RU.get(c,c) for c in nfc(w.strip().lower()).translate(PUNCT))
    return ' '.join(nfc(''.join(c for c in U.normalize('NFD',w.replace('ß','ss')) if not 0x300<=ord(c)<=0x36f)).split())
need(norm('Щёлкать')=='shchjolkat' and norm('movēre')=='movere','normalizer controls')
with zipfile.ZipFile(root/'unresolved.zip') as z:
    u=json.loads(z.read(entry(z,'receipt.json')));dev=u['query_ids'];Q={q:1<<i for i,q in enumerate(dev)}
    scopes={x['id']:x for x in map(json.loads,z.read(entry(z,'unresolved-worklist.jsonl')).splitlines())}
    sample=json.loads(z.read(entry(z,'model-inspection-sample.json')))
    with z.open(entry(z,'russian-projection-proposals.jsonl.gz')) as raw,gzip.GzipFile(fileobj=raw) as stream:
        rus={x['word']:int(x['mask'],16) for x in map(json.loads,stream)}
need(len(scopes)==2193 and len(Q)==112 and len(sample)==24,'previous scope')
# Only fixed metadata and old reviewed source donors. No words from unresolved rows are used to generate routes.
seeds=json.loads(seedfile.read_text())['seeds']
exact=C.defaultdict(int);patterns=C.defaultdict(int)
for q,ch,l,w,p in seeds:
    if q not in Q or not w:continue
    k=norm(w)
    if not k:continue
    if not l or ch=='reviewed_ancestor':exact[k]|=Q[q]
    if not l:patterns[k]|=Q[q]
trie={}
for p,m in patterns.items():
    node=trie
    for c in p:node=node.setdefault(c,{})
    node['']=m
@lru_cache(maxsize=200000)
def match(w):
    w=norm(w);e=exact.get(w,0);m=0
    for i in range(len(w)):
        node=trie
        for c in w[i:]:
            node=node.get(c)
            if node is None:break
            m|=node.get('',0)
    return e,m
def typed(frag):
    if not frag:return False
    label=frag.strip();m=re.search(r'\(([^()]*)\)\s*$',label)
    return (nfc((m.group(1) if m else label).lower()) in LANGMAP)
wanted=C.defaultdict(list)
for i,s in scopes.items():wanted[s['language'],s['word']].append(i)
articles=C.defaultdict(list);route=C.defaultdict(lambda:[0,0]);counts={}
with gzip.open(out/'untyped-link-routes.jsonl.gz','wt',encoding='utf8') as f,gzip.open(out/'unresolved-full-etymology.jsonl.gz','wt',encoding='utf8') as g:
    for ed,(pin,expected) in PINS.items():
        with zipfile.ZipFile(root/(ed+'.zip')) as z:
            fn=[x for x in z.namelist() if x.endswith('.gz')];need(len(fn)==1,'gzip entry')
            p=root/(ed+'-locked.gz')
            with z.open(fn[0]) as a,p.open('wb') as b:
                while data:=a.read(1024*1024):b.write(data)
        need(sha(p)==pin,'dictionary pin')
        ct=C.Counter()
        with gzip.open(p,'rb') as a:
            for n,raw in enumerate(a,1):
                x=json.loads(raw);l=x.get('lang_code');word=x.get('word')
                if l not in LANG or not isinstance(word,str) or not word:continue
                w=nfc(word);ct['articles']+=1
                e=m=0;ev=[]
                for slot,v in enumerate(x.get('etymology_links',[])):
                    if not isinstance(v,list) or len(v)!=2 or not all(isinstance(s,str) for s in v):continue
                    surface,target=v;page,sep,frag=target.partition('#')
                    if typed(frag):continue
                    a1=b1=0
                    for term in {surface,page}:
                        a2,b2=match(term);a1|=a2;b1|=b2
                    if a1 or b1:ev.append([slot,v,hex(a1),hex(b1)]);e|=a1;m|=b1
                if e or m:
                    r=route[l,w];r[0]|=e;r[1]|=m;ct['routed_articles']+=1
                    f.write(js(dict(edition=ed,line=n,language=l,word=w,pos=x.get('pos'),raw_sha256=hashlib.sha256(raw).hexdigest(),exact_mask=hex(e),form_mask=hex(m),links=ev))+'\n')
                ids=wanted.get((l,w))
                if ids:
                    # Actual pinned plural field; never infer a chain from link order.
                    texts=x.get('etymology_texts',[])
                    if isinstance(texts,str):texts=[texts]
                    if not isinstance(texts,list):texts=[]
                    if x.get('etymology_text') and isinstance(x['etymology_text'],str):texts=list(dict.fromkeys([*texts,x['etymology_text']]))
                    texts=[v for v in texts if isinstance(v,str) and v.strip()]
                    item=dict(edition=ed,line=n,language=l,word=w,pos=x.get('pos'),raw_sha256=hashlib.sha256(raw).hexdigest(),etymology_texts=texts,etymology_links=x.get('etymology_links',[]),senses=x.get('senses',[]),tags=x.get('tags',[]))
                    g.write(js(dict(**item,scope_ids=ids))+'\n')
                    for i in ids:articles[i].append(item)
                    ct['diagnostic_articles']+=1;ct['with_text']+=bool(texts)
        need(n==expected,'dictionary physical census');p.unlink();ct['physical_rows']=n;counts[ed]=dict(ct)
        print(ed,js(ct),flush=True)
with gzip.open(out/'untyped-link-proposals.jsonl.gz','wt',encoding='utf8') as f:
    for (l,w),ms in sorted(route.items()):f.write(js(dict(language=l,word=w,masks=[hex(m) for m in ms]))+'\n')
# Candidate routes are complete before the evaluation join.
with zipfile.ZipFile(root/'reference.zip') as z:
    pre='projections/development/';b=z.read(pre+'families.jsonl');need(hashlib.sha256(b).hexdigest()==json.loads(z.read(pre+'SHA256SUMS.json'))['families.jsonl'],'family metadata')
    fam={x['id']:x['element_id'] for x in map(json.loads,b.splitlines())}
with zipfile.ZipFile(root/'integrated.zip') as z:rr=[json.loads(b) for b in z.read(entry(z,'development-audit.jsonl')).splitlines()]
need(len(rr)==7108,'development census')
states=C.Counter();lang=C.defaultdict(C.Counter);textcounts=C.Counter();review_sample=[]
with (out/'development-updated-audit.jsonl').open('w',encoding='utf8') as f,(out/'model-worklist.jsonl').open('w',encoding='utf8') as g:
    for r in rr:
        q,l,w=fam[r['family']],r['language'],r['word'];bit=Q[q];old=r['retrieved'];ru=l=='ru' and bool(rus.get(w,0)&bit)
        ms=route.get((l,w),[0,0]);e,m=[bool(x&bit) for x in ms];new=e or m;found=old or ru or new
        state='previously_found' if old else 'russian_projection' if ru else 'untyped_link' if new else 'not_found'
        states[state]+=1;lang[l][state]+=1;lang[l]['records']+=1
        f.write(js(dict(**r,russian_projection=ru,untyped_exact=e,untyped_form=m,union_retrieved=found,state=state))+'\n')
        if not old:
            s=scopes[r['id']];ar=articles[r['id']]
            exact=[a for a in ar if a['pos']==s['pos'] and s['gloss'] and any(s['gloss'] in x.get('glosses',[]) for x in a['senses'])]
            et=[a for a in ar if a['etymology_texts']]
            ec=[a for a in exact if a['etymology_texts']]
            tc='exact_reading_and_text' if ec else 'text_reading_unresolved' if et else 'links_only' if any(a['etymology_links'] for a in ar) else 'no_text_or_link'
            textcounts[tc]+=1
            g.write(js(dict(**s,retrieval_state=state,evidence_state=tc,text_article_locators=[{k:a[k] for k in ('edition','line','raw_sha256','pos')} for a in et],exact_text_reading_locators=[{k:a[k] for k in ('edition','line','raw_sha256','pos')} for a in ec],decision='unresolved'))+'\n')
# Use full exact text for the prior sample, preserve duplicates and exact gloss slots.
for s in sample:
    i=s['id'];x=s['source'];matches=[a for a in articles[i] if (a['edition'],a['line'],a['raw_sha256'])==(x['edition'],x['line'],x['raw_sha256'])]
    need(len(matches)==1,'sample raw identity '+i);a=matches[0]
    slots=[n for n,v in enumerate(a['senses']) if s['gloss'] in v.get('glosses',[])]
    obj=dict(id=i,query=s['query'],element=s['element'],language=s['language'],word=s['word'],pos=s['pos'],gloss=s['gloss'],source=dict(edition=a['edition'],line=a['line'],sha256=a['raw_sha256'],pos=a['pos'],slots=slots,etymology_texts=a['etymology_texts']))
    review_sample.append(obj);print('MODEL_TEXT '+js(obj),flush=True)
(out/'model-text-sample.json').write_text(json.dumps(review_sample,ensure_ascii=False,indent=2)+'\n')
union=7108-states['not_found']
receipt=dict(schema='stage64-untyped-link-retrieval/1',source_lock=LOCK,query_ids=dev,split='development',control_opened=False,states=dict(states),by_language=lang,source_counts=counts,untyped_exact_pairs=sum(x[0].bit_count() for x in route.values()),untyped_form_pairs=sum(x[1].bit_count() for x in route.values()),full_text_diagnostic=dict(textcounts),development_retrieved=union,development_coverage=union/7108,new_memberships=0,production_changed=False,stage64_complete=False,seconds=time.monotonic()-t)
(out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('UNTYPED '+js({k:receipt[k] for k in ('states','by_language','untyped_exact_pairs','untyped_form_pairs','full_text_diagnostic','development_retrieved','development_coverage','seconds')}),flush=True)
