"""Replay source-local multi-step etymologies from the 759 unadjudicated article pairs."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from collect_selected_current_forms import collect
from intake_stage642 import dump

def run(work,editions,diagnostic):
    sys.path.insert(0,str(diagnostic))
    from raw_replay.replay import iter_routes,load,hk,STRONG
    parser,anchors,_=load()
    pin=json.loads((work/"additional-evidence-triage-receipt.json").read_text())["output_uncompressed_sha256"]
    raw=gzip.decompress((work/"additional-evidence-triage.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=pin:raise ValueError("queue changed")
    pairs=[r for r in map(json.loads,raw.splitlines()) if r["study_disposition"]=="exact_article_needs_sense_and_boundary"]
    if len(pairs)!=759:raise ValueError("wrong exact article queue")
    source_pins={l:h for l,u,_,h in [line.split("\t") for line in (editions/"sources.tsv").read_text().splitlines()]}
    supported=[];raw_lines=defaultdict(dict);already=defaultdict(list)
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        for r in pairs:
            q,l,w=(r[k] for k in ("query","language","word"));fam=q.replace(":element:",":family:",1)
            for sha,line,slot,s in d.execute("""SELECT archive_sha,line,slot,status FROM source_article_slot WHERE
                                          exact_family=? AND language=? AND word=?""",(fam,l,w)):
                already[q,l,w].append([sha,line,slot,s])
            for layer,h in r["source_modes"][r["study_disposition"]]:
                if layer!="all_native_source_replay":continue
                p,=d.execute("""SELECT payload FROM search_evidence WHERE query=? AND language=? AND word=? AND layer=? AND witness_sha=?""",(q,l,w,layer,h)).fetchone()
                if sha256(p.encode()).hexdigest()!=h:raise ValueError("different prior witness bytes")
                payload=json.loads(p);e=payload["witness"]
                if e["source_sha256"]!=source_pins[l] or e["edition"]!="enwiktionary-"+l:raise ValueError("wrong edition")
                if raw_lines[l].setdefault(e["line"],e["raw_sha256"])!=e["raw_sha256"]:raise ValueError("line mismatch")
                supported.append((q,l,w,h,payload))
    print("INPUTS",len(pairs),len(supported),{l:len(v) for l,v in raw_lines.items()},flush=True)
    rows=[]
    cache=work/"nested-source-exact-raw-cache.json.gz"
    if cache.exists():
        data=json.loads(gzip.decompress(cache.read_bytes()))
        if data["requests"]!={l:{str(n):v for n,v in d.items()} for l,d in raw_lines.items()}:raise ValueError("cached requests differ")
        reopened={l:{int(i):r for i,r in rows.items()} for l,rows in data["reopened"].items()}
    else:
        with ProcessPoolExecutor(max_workers=4) as pool:
            jobs={l:pool.submit(collect,editions/f"{l}.gz",locs) for l,locs in raw_lines.items()}
            reopened={l:j.result() for l,j in jobs.items()}
        cache.write_bytes(gzip.compress(json.dumps({"reopened":reopened,"requests":raw_lines},ensure_ascii=False).encode(),mtime=0))
    bypair=defaultdict(list)
    for q,l,w,h,p in supported:
        e=p["witness"];a=reopened[l][e["line"]]
        if (a["word"],a["pos"])!=(w,e["pos"]):raise ValueError("word or POS changed")
        source={"lang_code":l,"etymology_templates":a["etymology_templates"]}
        hits=[(anchor,method,proof) for anchor,method,proof in iter_routes(source,parser,anchors)
               if anchor["query"]==q and method==p["method"] and json.loads(json.dumps(proof))==e["proof"] and json.loads(json.dumps(anchor))==e["anchor"]]
        if not hits:
            print("MISMATCH",q,l,w,e["line"],p["method"],e["proof"].get("template_slot"),e["anchor"].get("word"),
                [(a["query"],m,c.get("template_slot"),a.get("word")) for a,m,c in iter_routes(source,parser,anchors)][:30],flush=True)
            raise ValueError("current parser does not support the retained article route")
        path=e["proof"]["path"]
        glosses=[i for i,g in enumerate(a["reading_slots"]) if g["glosses"] and not g["form_of"] and not g["alt_of"]]
        if not glosses:status="source_has_no_independent_lexical_reading"
        elif any(step["relation"] not in STRONG for step in path):status="article_tree_contains_non_ancestry_steps_no_boundary_proof"
        elif len(glosses)!=1:status="multiple_lexical_readings_require_exact_binding"
        else:status="directional_history_and_unique_reading_current_boundary_open"
        rows.append({"query":q,"language":l,"word":w,"witness_sha256":h,"source_line":e["line"],"source_raw_sha256":e["raw_sha256"],
            "source_archive_sha256":e["source_sha256"],"slot_choices":glosses,"source_pos":a["pos"],
            "historical_path":path,"route_status":status,"current_membership_inferred":False})
        bypair[q,l,w].append(status)
    coverage=[]; c=Counter()
    for r in pairs:
        k=tuple(r[x] for x in ("query","language","word")); a=already.get(k,[]); paths=bypair.get(k,[])
        if a: c[k[1],"existing_native_articles_with_scoped_outcomes"]+=1
        if paths: c[k[1],"nested_source_article_route_replayed"]+=1
        if not a and not paths:c[k[1],"other_exact_source_needed"]+=1
        coverage.append({"query":k[0],"language":k[1],"word":k[2],"prior_exact_native_scopes":a,
            "nested_source_statuses":dict(Counter(paths)),"published_membership_changed":False})
    rec={"pairs":len(pairs),"nested_source_routes":len(rows),"unique_raw_articles":sum(map(len,raw_lines.values())),
         "verified_article_context_sha256":sha256(gzip.decompress(cache.read_bytes())).hexdigest(),
         "route_states":dict(Counter(r["route_status"] for r in rows)),
         "nonexclusive_study_coverage":[[l,k,n] for (l,k),n in sorted(c.items())],
         "replayed_routes_sha256":dump(work/"nested-source-routes-replay.jsonl.gz",rows),
         "coverage_sha256":dump(work/"exact-article-candidate-coverage-759.jsonl.gz",coverage),
         "production_changed":False}
    (work/"nested-article-route-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions","diagnostic"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions,a.diagnostic)
