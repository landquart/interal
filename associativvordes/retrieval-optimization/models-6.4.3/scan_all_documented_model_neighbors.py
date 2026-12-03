"""Finite reverse documentary scan, pinned by language. Leads are never memberships."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from hashlib import file_digest, sha256
import unicodedata as U

from inventory_model_frequency_scopes import dump, digest, sql, BASE_LOCK, MEMBER_LOCK
from bind_direct_archive_formations import derive

PLAIN={"noun","adj","verb","adv"}
EDGE={"inh","inh+","bor","bor+","der","der+","lbor","lbor+","slbor","clq","pclq","ubor"}
PIECE={"suffix","prefix","affix","af","compound","compound+","com+"}
def norm(w):
    return U.normalize("NFC",w).casefold().strip()
def dat(p):
    with gzip.open(p,'rt',encoding='utf-8') as f:return list(map(json.loads,f))
def model_anchors(rows):
    seeds=defaultdict(lambda:defaultdict(set))
    originals=defaultdict(set)
    for m in rows:
        key=m["documented_model"]
        if not key or m["authority"] not in {"exact_confirmed_archive_scope","owner_accepted","prior_owner_working_scope"}:continue
        l=m["language"]
        seeds[l][(l,norm(m["word"]))].add(key)
        originals[key].add(norm(m["word"]))
        _,_,kind,*rest=key.split(":")[2:]
        if kind=="latin-pivot" and len(rest)==1:
            seeds[l]["la",norm(rest[0])].add(key)
        if kind=="native-pivot" and len(rest)==1:
            seeds[l][l,norm(rest[0])].add(key)
    return seeds,originals

def get_edges(t,l):
    name=t.get("name");a=t.get("args") or {}
    if a.get("1")!=l:return
    if name in PIECE:
        for i in range(2,4):
            w=a.get(str(i))
            if not isinstance(w,str) or w.startswith("-") or w.endswith("-"):continue
            for kind,x in derive(t,l,w):yield (l,norm(w)),kind,x
    elif name in EDGE:
        lang,w=a.get("2"),a.get("3")
        if isinstance(lang,str) and isinstance(w,str) and lang and w and w!="-":
            yield (lang,norm(w)),"cross_language_source:"+name,None

def scan(l,path,expected,lines,anchors):
    if digest(path)!=expected:raise ValueError(l+" source checksum")
    candidates=defaultdict(list); n=0
    with gzip.open(path,"rb") as f:
        for n,raw in enumerate(f,1):
            # Exports suppress empty etymology arrays; avoid decoding unrelated rows.
            if b'"etymology_templates"' not in raw:continue
            a=json.loads(raw)
            if a.get("lang_code")!=l or a.get("pos") not in PLAIN or not isinstance(a.get("word"),str):continue
            word=a["word"]
            ordinary=[i for i,s in enumerate(a.get("senses") or [])
                      if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if not ordinary:continue
            items=defaultdict(set)
            for j,t in enumerate(a.get("etymology_templates") or []):
                for base,edge,part in get_edges(t,l):
                    if base==(l,norm(word)):continue
                    for m in anchors.get(base,()):
                        items[m].add((j,base[0],base[1],edge,part or ""))
            if items:
                h=sha256(raw).hexdigest()
                for m,wit in items.items():
                    candidates[m,word,a["pos"]].append([n,h,ordinary,sorted(wit)])
    if n!=lines:raise ValueError("incomplete dictionary lane "+l)
    return n,dict(candidates)

def run(work,base,overlay,editions,adjacency_cache=None):
    if (digest(base),digest(overlay))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("wrong source snapshots")
    bindings=dat(work/"integrated-reviewed-bindings.jsonl.gz")
    seeds,originals=model_anchors(bindings)
    cvs=json.loads((work.parent/"interal642"/"six-edition-head-reopening-receipt.json").read_text())["by_language"]
    pins={f[0]:f[3] for line in (editions/"sources.tsv").read_text().splitlines() if (f:=line.split("\t"))}
    families={r["documented_model"]:r["family"] for r in bindings if r["documented_model"]}
    route=defaultdict(set);freq={}
    with sql(base) as d,sql(overlay) as o:
        for i,f,l,w in d.execute("SELECT id,family,language,word FROM archival_diagnostic"):
            route[f,l,norm(w)].add("archive")
        for (f,l,w) in d.execute("SELECT query,language,word FROM proposal"):
            route[f.replace("et11:element:","et11:family:"),l,norm(w)].add("previous_proposal")
        for (f,l,w) in o.execute("SELECT query,language,word FROM added_search_pair"):
            route[f.replace("et11:element:","et11:family:"),l,norm(w)].add("new_proposal")
        for l,w,p in d.execute("SELECT language,word,payload FROM spelling_frequency WHERE mode='exact'"):
            freq[l,w]=json.loads(p)["F"]
    out=[]; summaries={}
    if adjacency_cache is not None:
        from cached_direct_neighbor_queries import scan_cached_direct
        worker=scan_cached_direct
        opts={"cache":adjacency_cache}
    else:
        worker=scan
        opts={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs={l:pool.submit(worker,l,editions/(l+".gz"),pins[l],cvs[l]["source_lines"],dict(seeds[l]),**opts) for l in sorted(pins)}
        for l,t in jobs.items():
            n,rows=t.result();c=Counter()
            for (m,word,pos),loc in sorted(rows.items()):
                seen=sorted(route.get((families[m],l,norm(word)),()))
                c["candidates"]+=1
                if not seen:c["not_in_saved_search_routes"]+=1
                if "archive" not in seen:c["not_in_archival_scopes"]+=1
                if norm(word) in originals[m]:c["already_documented_model_word"]+=1
                out.append({"language":l,"model":m,"family":families[m],"word":word,"pos":pos,
                       "saved_routes":seen,"source_pin":pins[l],"exact_dictionary_loci":loc,
                       "existing_spelling_F_not_lexical":freq.get((l,word)),
                       "accepted_membership":False,"model_assignment":None,
                       "model_pool_certified":False,"representative":None})
            summaries[l]={"source_rows":n,"indexed_model_anchor_names":len(seeds[l]),**c}
            print(l,summaries[l],flush=True)
    result={"documented_models_screened":len(originals),"finite_dictionary_editions":len(pins),
          "by_language":summaries,"candidate_rows":len(out),
          "output_sha256":dump(work/"all-documented-model-reverse-neighbors.jsonl.gz",out),
          "model_pools_closed":0,"production_changed":False}
    (work/"all-documented-model-reverse-neighbors-receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    return result

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","overlay","editions"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--adjacency-cache",type=Path)
    a=p.parse_args()
    print(run(a.work.resolve(),a.base,a.overlay,a.editions,a.adjacency_cache),flush=True)
