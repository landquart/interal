"""Rebind graph candidates to explicit source article reading options, without novelty admission."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sqlite3
import sys
from intake_stage642 import dump

DIRECT={"bor","bor+","lbor","slbor","obor","ubor","inh","inh+","der","der+",
        "borrowed","borrowed_from","learned borrowing","inherited","derived","derived_from"}

def run(work,diag):
    sys.path.insert(0,str(diag))
    from raw_replay.replay import hk,load
    from typed_paths import operands
    _,anchor,_=load()
    active=defaultdict(set)
    for k,seeds in anchor.items():
        active[k].update(q["query"] for q in seeds)
    proof=json.loads((work/"six-edition-head-reopening-receipt.json").read_text())
    scope_raw=gzip.decompress((work/"graph-and-form-screen-source-bindings.jsonl.gz").read_bytes())
    scope_sha=json.loads((work/"graph-and-form-screen-source-receipt.json").read_text())["uncompressed_sha256"]
    if sha256(scope_raw).hexdigest()!=scope_sha:raise ValueError("unexpected worklist proof")
    scope=[x for x in map(json.loads,scope_raw.splitlines()) if "query" in x["scope"]]
    if len(scope)!=12059:raise ValueError("incomplete graph-only input")
    by=defaultdict(list); historical={}
    for l,row in proof["by_language"].items():
        raw=gzip.decompress((work/f"reopened-exact-articles-{l}.jsonl.gz").read_bytes())
        if sha256(raw).hexdigest()!=row["output_uncompressed_sha256"]:raise ValueError("article-result pin changed")
        for a in map(json.loads,raw.splitlines()):
            by[l,a["word"]].append(a)
            direct=[]
            for j,t in enumerate(a["etymology_templates"]):
                for rel,ll,title in operands(t,l,False):
                    rel=rel.removeprefix("ety:")
                    k=hk(ll,title)
                    if rel in DIRECT and k in active:
                        direct.append({"slot":j,"relation":rel,"title":title,"language":ll,"family_anchors":sorted(active[k])})
            historical[l,a["line"]]=direct
    rows=[];counts=Counter()
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for x in scope:
            r=x["scope"];q,l,w=(r[k] for k in ("query","language","word")); c=by.get((l,w),())
            old={}
            for h,p in db.execute("""SELECT witness_sha,payload FROM search_evidence WHERE query=? AND language=? AND word=?
                                        AND layer='full_english_edition'""",(q,l,w)):
                v=json.loads(p); e=v["edges"][-1]
                old[e["line"],e["sha256"]]=(h,len(v["edges"]))
            paths=[]
            for a in c:
                lref=(a["line"],a["raw_sha256"])
                direct=[p for p in historical[l,a["line"]] if q in p["family_anchors"]]
                if old.get(lref) is None and not direct:continue
                slots=[s["slot"] for s in a["reading_slots"] if s["glosses"] and not s["alt_of"] and not s["form_of"]]
                paths.append({"archive_sha256":a["pin"],"line":a["line"],"raw_sha256":a["raw_sha256"],"pos":a["pos"],
                             "lexical_slots":slots,"direct_historical_edges":direct,"parent_graph_witness":old.get(lref)})
            if any(p["direct_historical_edges"] and p["lexical_slots"] for p in paths):
                status="exact_article_with_direct_family_history_boundary_pending"
            elif any(p["parent_graph_witness"] and p["lexical_slots"] for p in paths):
                status="exact_terminal_article_chain_sense_and_boundary_pending"
            elif paths:
                status="path_article_no_independent_lexical_reading"
            elif c or x["retained_titles"]:
                status="title_found_graph_path_not_bound_at_article_level"
            else:status="no_exact_title_in_nine_replayed_source_inputs"
            counts[l,status]+=1
            rows.append({"query":q,"language":l,"word":w,"source_options":paths,"disposition":status,
                        "known_exact_titles":len(c),"retained_cache_titles":len(x["retained_titles"]),
                        "no_membership_inferred":True})
    rep={"worklist":len(rows),"by_language_and_disposition":[list(k)+[v] for k,v in sorted(counts.items())],
        "total_by_disposition":dict(Counter(x["disposition"] for x in rows)),
        "output_uncompressed_sha256":dump(work/"rebound-graph-evidence-12059.jsonl.gz",rows),
        "status":"source_reading_evidence_reconstructed_not_a_membership_decision","closed_test_used":False,"production_changed":False}
    (work/"rebound-graph-evidence-receipt.json").write_text(json.dumps(rep,sort_keys=True,indent=2)+"\n")
    print(rep)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","diagnostic"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.diagnostic)
