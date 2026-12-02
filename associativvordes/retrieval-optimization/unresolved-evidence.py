#!/usr/bin/env python3
"""Targeted unresolved-development evidence extraction and existing Russian projection experiment.
No reference word influences proposal generation; audit records are opened only for diagnosis.
No reference or canonical membership modifications."""
import collections as C,gzip,hashlib,json,pathlib,sys,unicodedata as U,zipfile,time
root,out,seedfile=map(pathlib.Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
t=time.monotonic()
LOCK={'integrated':'d5032cfec65733ac6fcdecb0a9ce1b476e8228ee2e49a8500d35e1c79cea0f3d','reference':'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','native':'cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220','source':'fcda8ff632489b1554e75500287b534b478d050f4aab27c5d77c06869afdf518','de':'1cd22c632dbbb96742fa1e93370eb5717bb6c04acf0c63bde93693e5fba805b6','ru':'40d3760fca829ffbb94367a24372c89646295fa12fcc48263ac9e798052eb705'}
PINS={'de':('3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153),'ru':('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018)}
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def nfc(x):return U.normalize('NFC',x)
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def entry(z,n):
    ns=[x for x in z.namelist() if x.rsplit('/',1)[-1]==n];need(len(ns)==1,'entry '+n);return ns[0]
def gzrows(z,n):
    with z.open(entry(z,n)) as raw,gzip.GzipFile(fileobj=raw) as stream:
        for b in stream:yield json.loads(b)
for k,v in LOCK.items():need(sha(root/(k+'.zip'))==v,'archive pin '+k)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scaling-stage-6.1'))
from historical_links import cross
from wiktextract_index import RU
def project(w):return ''.join(RU.get(c,c) for c in w) if w and all(c in RU or c in '- ' for c in w) else None
def strips(s):return ''.join(c for c in U.normalize('NFD',s.lower()) if not U.combining(c))
# Seed generation restricted to independently generated development query IDs.
with zipfile.ZipFile(root/'native.zip') as z:
    receipt=json.loads(z.read(entry(z,'receipt.json')));dev=sorted(receipt['query_stats']);Q={q:1<<i for i,q in enumerate(dev)}
    native=C.defaultdict(int)
    for x in gzrows(z,'graph-routes.jsonl.gz'):
        if 'word' in x and x['language']=='ru' and x['channel'] in ('native_exact_graph','native_ancestor_expansion'):native[nfc(x['word'])]|=Q[x['query']]
seeds=json.loads(seedfile.read_text())['seeds']
patterns=C.defaultdict(int)
for q,ch,l,w,p in seeds:
    if q not in Q or not w or l not in ('','ru'):continue
    for v in cross(strips(w)):
        if v:patterns[v]|=Q[q]
trie={}
for p,m in patterns.items():
    node=trie
    for c in p:node=node.setdefault(c,{})
    node['']=m
def form(w):
    m=0;s=w.lower()
    for i in range(len(s)):
        node=trie
        for c in s[i:]:
            node=node.get(c)
            if node is None:break
            m|=node.get('',0)
    return m
# Prepare diagnostic reference records, kept out of search functions above.
with zipfile.ZipFile(root/'reference.zip') as z:
    pre='projections/development/';ledger=json.loads(z.read(pre+'SHA256SUMS.json'))
    def table(n):
        f=n+'.jsonl';b=z.read(pre+f);need(hashlib.sha256(b).hexdigest()==ledger[f],'reference ledger '+n);return {x['id']:x for x in map(json.loads,b.splitlines())}
    fam,lex,sense,mem=map(table,('families','lexemes','senses','effective_memberships'))
    elements=table('elements')
with zipfile.ZipFile(root/'integrated.zip') as z:
    rr=[json.loads(b) for b in z.read(entry(z,'development-audit.jsonl')).splitlines()]
need(len(rr)==7108,'development census')
missing={r['id']:r for r in rr if not r['retrieved']};need(len(missing)==2193,'missing census')
scope={};wanted=C.defaultdict(list)
for i,r in missing.items():
    m=mem[i];l=lex[m['lexeme_id']];s=sense[m['sense_id']];q=fam[r['family']]['element_id']
    need(l['language']==r['language'] and nfc(l['lemma_candidate'])==r['word'] and s['lexeme_id']==l['id'],'reference identity')
    scope[i]=dict(r,query=q,element=elements[q]['form'],pos=l.get('pos'),gloss=s.get('gloss'),lexeme_id=l['id'],sense_id=s['id'])
    wanted[r['language'],r['word']].append(i)
# Audit missing records by spelling, but independently compute new Russian proposals for ALL dictionary entries.
articles=C.defaultdict(list);new=C.defaultdict(int);stats={}
with gzip.open(out/'unresolved-source-articles.jsonl.gz','wt',encoding='utf8') as log,gzip.open(out/'russian-projection-routes.jsonl.gz','wt',encoding='utf8') as routes:
    for ed,(pin,expected) in PINS.items():
        with zipfile.ZipFile(root/(ed+'.zip')) as z:
            fn=[x for x in z.namelist() if x.endswith('.gz')];need(len(fn)==1,'dictionary gzip entry')
            p=root/(ed+'-locked.gz')
            with z.open(fn[0]) as a,p.open('wb') as b:
                while data:=a.read(1024*1024):b.write(data)
        need(sha(p)==pin,'dictionary pin')
        ct=C.Counter()
        with gzip.open(p,'rb') as f:
            for n,raw in enumerate(f,1):
                a=json.loads(raw);l=a.get('lang_code');word=a.get('word')
                if not isinstance(word,str) or not word:continue
                w=nfc(word)
                if l=='ru':
                    x=form(w);pr=project(w.lower());y=native.get(pr,0) if pr is not None else 0
                    if x or y:
                        new[w]|=x|y;ct['russian_routes']+=1
                        routes.write(js(dict(edition=ed,line=n,language=l,word=w,pos=a.get('pos'),raw_sha256=hashlib.sha256(raw).hexdigest(),cross_mask=hex(x),native_projection_mask=hex(y)))+'\n')
                ids=wanted.get((l,w))
                if not ids:continue
                h=hashlib.sha256(raw).hexdigest();ct['unresolved_articles']+=1
                item=dict(edition=ed,line=n,raw_sha256=h,language=l,word=w,pos=a.get('pos'),etymology_text=a.get('etymology_text'),etymology_links=a.get('etymology_links',[]),derived=a.get('derived',[]),senses=a.get('senses',[]),article_tags=a.get('tags',[]))
                log.write(js(dict(**item,scope_ids=ids))+'\n')
                for i in ids:articles[i].append(item)
        need(n==expected,'dictionary full census');p.unlink();ct['physical_rows']=n;stats[ed]=dict(ct)
        print(ed,js(ct),flush=True)
# Native exact carrier data for every missing spelling. No inferred relation direction.
native_articles=C.defaultdict(list)
with zipfile.ZipFile(root/'source.zip') as z:
    b=z.read(entry(z,'etymdb_values.csv'));need(hashlib.sha256(b).hexdigest()=='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','native values pin')
    with gzip.open(out/'unresolved-native-carriers.jsonl.gz','wt',encoding='utf8') as f:
        for n,raw in enumerate(b.splitlines(keepends=True),1):
            x=raw.rstrip(b'\r\n').decode().split('\t');k=(x[1],nfc(x[3]));ids=wanted.get(k)
            if ids:
                item=dict(node=x[0],language=x[1],word=x[3],source_line=n,source_sha256=hashlib.sha256(raw).hexdigest(),raw_fields=x)
                for i in ids:native_articles[i].append(item)
                f.write(js(dict(**item,scope_ids=ids))+'\n')
        need(n==1885106,'native census')
counts=C.Counter();lang=C.defaultdict(C.Counter);family=C.defaultdict(C.Counter);review=[]
with (out/'unresolved-worklist.jsonl').open('w',encoding='utf8') as f:
    for i,s in sorted(scope.items()):
        ar=articles[i];na=native_articles[i]
        exact=[a for a in ar if a['pos']==s['pos'] and s['gloss'] and any(s['gloss'] in x.get('glosses',[]) for x in a['senses'])]
        et=[a for a in ar if a['etymology_text'] or a['etymology_links']]
        hit=s['language']=='ru' and bool(new.get(s['word'],0)&Q[s['query']])
        state='new_russian_projection_candidate' if hit else 'exact_reading_with_etymology' if any(a in et for a in exact) else 'article_etymology_scope_unresolved' if et else 'source_carrier_without_etymology' if ar or na else 'no_exact_carrier'
        counts[state]+=1;lang[s['language']][state]+=1;family[s['family']][state]+=1
        loc=[{k:a[k] for k in ('edition','line','raw_sha256','pos')} for a in ar]
        f.write(js(dict(**s,state=state,article_locators=loc,exact_reading_locators=[{k:a[k] for k in ('edition','line','raw_sha256','pos')} for a in exact],native_carriers=na,decision='unresolved'))+'\n')
        if et:
            a=sorted(et,key=lambda a:(a not in exact, not bool(a['etymology_text']),a['edition'],a['line']))[0]
            review.append((s['language'],s['family'],i,dict(id=i,query=s['query'],element=s['element'],language=s['language'],word=s['word'],pos=s['pos'],gloss=s['gloss'],source={k:a[k] for k in ('edition','line','raw_sha256','pos','etymology_text','etymology_links')},source_glosses=[x.get('glosses',[]) for x in a['senses']],exact_reading=a in exact)))
# Output representative cases for actual model inspection; full worklist and complete source evidence are retained.
# This is an inspection sample, not a cutoff to the index.
sample=[];seen=set()
for l in ('en','de','fr','es','it','ru'):
    rows=sorted((x for x in review if x[0]==l),key=lambda x:(not x[3]['exact_reading'],x[1],x[2]))
    for _,fam,i,r in rows:
        if (l,fam) in seen:continue
        seen.add((l,fam));sample.append(r)
        if sum(x['language']==l for x in sample)>=4:break
for r in sample:print('MODEL_CASE '+js(r),flush=True)
(out/'model-inspection-sample.json').write_text(json.dumps(sample,ensure_ascii=False,indent=2)+'\n')
# Full proposal census, no reference-derived words as search seeds.
with gzip.open(out/'russian-projection-proposals.jsonl.gz','wt',encoding='utf8') as f:
    for w,m in sorted(new.items()):f.write(js(dict(word=w,mask=hex(m)))+'\n')
report=dict(schema='stage64-unresolved-evidence/1',source_lock=LOCK,query_ids=dev,split='development',control_opened=False,missing_records=len(scope),states=dict(counts),by_language=lang,by_family=family,source_counts=stats,russian_candidate_pairs=sum(m.bit_count() for m in new.values()),new_exact_spelling_matches=counts['new_russian_projection_candidate'],combined_coverage=(4915+counts['new_russian_projection_candidate'])/7108,model_sample_records=len(sample),new_canonical_memberships=0,production_changed=False,stage64_complete=False,seconds=time.monotonic()-t)
(out/'receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('UNRESOLVED '+js({k:report[k] for k in ('states','by_language','russian_candidate_pairs','new_exact_spelling_matches','combined_coverage','model_sample_records','seconds')}),flush=True)
