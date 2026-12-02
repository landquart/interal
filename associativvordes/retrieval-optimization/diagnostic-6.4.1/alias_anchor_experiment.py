"""Search documented former family labels in pinned historical source evidence; candidate-only."""
import argparse
from collections import Counter, defaultdict, deque
import gzip, hashlib, json, re, sqlite3, time, unicodedata, zipfile
from pathlib import Path
from owner_anchor_experiment import PINS,digest

HISTORICAL_PIN='867cbfb5dd10ef0e70753183d0499dfbc9d534a8b954f2e7c1f84520a80114d0'
HISTORICAL='64_resume/unresolved-final/historical-articles.jsonl.gz'
PARADIGMS='64_resume/paradigm/paradigms.jsonl'
LANGUAGES={'en','de','fr','es','it','ru'}

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c))

def run(inputs, provenance1, provenance2, output):
    start=time.perf_counter()
    for name,pin in PINS.items():
        if digest(inputs/name)!=pin: raise ValueError(name)
    db=sqlite3.connect((inputs/'base.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    for name in ('chain','glemm'):db.execute(f'ATTACH DATABASE ? AS {name}',((inputs/(name+'.sqlite')).resolve().as_uri()+'?mode=ro',))
    aliases=defaultdict(set); active=defaultdict(set)
    for q,form,payload in db.execute('SELECT id,form,payload FROM query_metadata'):
        if not form:continue
        active[norm(form)].add(q)
        meta=json.loads(payload)
        if not isinstance(meta,dict):continue
        for old in meta.get('previous_labels',[]):
            if norm(old)!=norm(form):aliases[norm(old)].add(q)
    ambiguous={a for a,qs in aliases.items() if len(qs)!=1 or active[a]-qs}
    aliases={a:next(iter(qs)) for a,qs in aliases.items() if a not in ambiguous}
    nodes={i:(l,w) for i,l,w in db.execute('SELECT id,language,word FROM chain.node')}; lookup=defaultdict(set)
    for i,(l,w) in nodes.items():
        if l not in LANGUAGES:lookup[l,norm(w)].add(i)
    outgoing=defaultdict(list)
    for eid,src,dst in db.execute('SELECT id,source,target FROM chain.edge ORDER BY id'):outgoing[src].append((dst,eid))
    seedsets={k:defaultdict(list) for k in ('exact_title','explicit_root','paradigm')}; census=Counter()
    def add(kind,alias,lang,word,proof):
        q=aliases.get(alias)
        if not q:return
        ids=lookup[lang,norm(word)]
        if len(ids)!=1:return
        node=next(iter(ids)); seedsets[kind][q,node].append(dict(proof,alias=alias,word=word,language=lang))
    with zipfile.ZipFile(provenance2) as z:
        with z.open(HISTORICAL) as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=HISTORICAL_PIN:raise ValueError('historical cache pin')
        with z.open(HISTORICAL) as compressed,gzip.GzipFile(fileobj=compressed) as f:
            for raw in f:
                r=json.loads(raw); a=r['article'];lang=a.get('lang_code');word=a.get('word','');census[lang]+=1
                if not word or lang in LANGUAGES:continue
                if 'form-of' in a.get('tags',[]):continue
                proof={'edition':r['edition'],'line':r['line'],'raw_sha256':r['raw_sha256']}
                add('exact_title',norm(word),lang,word,proof)
                for slot,txt in enumerate(a.get('etymology_texts',[])):
                    if not re.search(r'Wurzel|корен|root|radical|radice|raíz',txt,re.I):continue
                    for alias in aliases:
                        if re.search(r'(?<!\w)'+re.escape(alias)+r'[-.]',norm(txt)):
                            add('explicit_root',alias,lang,word,dict(proof,slot=slot))
    with zipfile.ZipFile(provenance1) as z:
        manifest={r['path']:r['sha256'] for r in json.loads(z.read('MANIFEST.json'))}
        with z.open(PARADIGMS) as f:
            pin=hashlib.file_digest(f,'sha256').hexdigest()
            if pin!=manifest[PARADIGMS]:raise ValueError('paradigm cache pin')
        with z.open(PARADIGMS) as f:
            for raw in f:
                r=json.loads(raw);add('paradigm',norm(r['stem']),'la',r['head'],r)
    variants={};timings={}
    def baseline(key):return any(db.execute(f'SELECT 1 FROM {t} WHERE query=? AND language=? AND word=?',key).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
    for kind,seeds in seedsets.items():
        t=time.perf_counter(); result={}
        for q,node in sorted(seeds):
            seen={node};todo=deque([(node,())]);proof=seeds[q,node]
            while todo:
                source,path=todo.popleft()
                for target,edge in outgoing.get(source,()):
                    if target in seen:continue
                    seen.add(target);next_path=path+(edge,);todo.append((target,next_path))
                    lang,word=nodes[target]
                    if lang not in LANGUAGES:continue
                    k=(q,lang,word)
                    if k not in result and not baseline(k):result[k]={'seed':node,'source':proof,'edges':next_path,'status':'candidate_only'}
        variants[kind]=result;timings[kind]=time.perf_counter()-t
    with gzip.open(inputs/'frozen.jsonl.gz','rt') as f:rows=[r for r in map(json.loads,f) if r.get('split')=='development' and r.get('registered') is True]
    misses=[r for r in rows if not baseline((r['query'],r['language'],r['word']))]
    assert len(rows)==7108 and len(misses)==800
    exclusions={(f.replace('et11:family:','et11:element:',1),l,w) for f,l,w in db.execute("SELECT d.family_id,e.language,e.word FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'")}
    metrics={'historical_pin':HISTORICAL_PIN,'paradigm_pin':pin,'historical_articles':sum(census.values()),'aliases':aliases,'ambiguous_aliases_skipped':sorted(ambiguous),'variants':{},'development':len(rows),'baseline_misses':len(misses),'independent_test_used':False,'new_memberships':0,'production_changed':False}
    output.mkdir(parents=True,exist_ok=True)
    for k,data in variants.items():
        hits=[r for r in misses if (r['query'],r['language'],r['word']) in data]
        metrics['variants'][k]={'seeds':len(seedsets[k]),'novel_pairs':len(data),'by_language':dict(Counter(x[1] for x in data)),'development_hits':len(hits),'hit_ids':[r['id'] for r in hits],'known_excluded_spelling_overlap':len(set(data)&exclusions),'linguistic_false_positives':None,'seconds':round(timings[k],6)}
        with (output/(k+'.jsonl')).open('w',encoding='utf-8') as f:
            for key,proof in sorted(data.items()):f.write(json.dumps(dict(proof,query=key[0],language=key[1],word=key[2]),ensure_ascii=False,sort_keys=True)+'\n')
    metrics['seconds']=time.perf_counter()-start
    (output/'alias-anchor-experiment.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n');print(json.dumps(metrics,ensure_ascii=False,indent=2));db.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('inputs','provenance1','provenance2','output'):p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args();run(a.inputs,a.provenance1,a.provenance2,a.output)
