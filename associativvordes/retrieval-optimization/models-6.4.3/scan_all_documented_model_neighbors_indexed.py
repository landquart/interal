"""Indexed provenance join for the fixed 6.4.3 exact reverse scan."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump, digest, sql, BASE_LOCK, MEMBER_LOCK
from scan_all_documented_model_neighbors import dat, model_anchors, norm, scan

def run(work,base,overlay,editions,adjacency_cache=None):
    if (digest(base),digest(overlay))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("wrong source snapshots")
    bindings=dat(work/"integrated-reviewed-bindings.jsonl.gz")
    seeds,originals=model_anchors(bindings)
    cvs=json.loads((work.parent/"interal642"/"six-edition-head-reopening-receipt.json").read_text())["by_language"]
    pins={f[0]:f[3] for line in (editions/"sources.tsv").read_text().splitlines() if (f:=line.split("\t"))}
    families={r["documented_model"]:r["family"] for r in bindings if r["documented_model"]}
    from saved_documentary_route_lookup import collect_saved_routes
    freq={}
    with sql(base) as d:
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
        finished={l:t.result() for l,t in jobs.items()}
    keys={(families[m],l,norm(word)) for l,(_,rows) in finished.items() for m,word,_ in rows}
    with sql(base) as d,sql(overlay) as o:
        route=collect_saved_routes(d,o,keys)
    for l,(n,rows) in finished.items():
        c=Counter()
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
