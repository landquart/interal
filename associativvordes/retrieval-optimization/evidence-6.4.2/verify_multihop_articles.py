"""Reopen each archived multi-hop article and measure unresolved sense continuity."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import file_digest,sha256
from pathlib import Path
import gzip
import json
import sqlite3
import sys
from intake_stage642 import dump

def collect(path,pin,lines,words):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin:raise ValueError(f"{path}: wrong byte snapshot")
    exact={}; headings=defaultdict(list)
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            a=json.loads(b)
            if i in lines:exact[i]=(sha256(b).hexdigest(),a)
            if (a.get("lang_code"),a.get("word")) not in words:continue
            lexical=[j for j,s in enumerate(a.get("senses",[])) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            headings[a["lang_code"],a["word"]].append({"line":i,"pos":a.get("pos"),"lexical_slots":lexical})
    if set(exact)!=lines:raise ValueError(f"{path}: missing requested source lines")
    return exact,dict(headings)

def run(work,editions,diagnostic):
    sys.path.insert(0,str(diagnostic))
    from typed_paths import operands,source_key
    f=work/"rebound-graph-evidence-12059.jsonl.gz"; data=gzip.decompress(f.read_bytes())
    proof=json.loads((work/"rebound-graph-evidence-receipt.json").read_text())
    if sha256(data).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("wrong worklist")
    pins={l:(u,h) for l,u,_,h in [line.split("\t") for line in (editions/"sources.tsv").read_text().splitlines()]}
    paths=[]; pairs=set(); line_ids=defaultdict(set); targets=defaultdict(set)
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for r in map(json.loads,data.splitlines()):
            q,l,w=(r[k] for k in ("query","language","word"))
            for p in r["source_options"]:
                h=p["parent_graph_witness"]
                if not h or h[1]<2 or not p["lexical_slots"]:continue
                raw,=db.execute("""SELECT payload FROM search_evidence WHERE query=? AND language=? AND word=?
                                   AND layer='full_english_edition' AND witness_sha=?""",(q,l,w,h[0])).fetchone()
                v=json.loads(raw)
                if len(v["edges"])!=h[1] or tuple(v["edges"][-1]["target"])!=(l,w):raise ValueError("route scope mismatch")
                paths.append((q,l,w,h[0],p,v));pairs.add((q,l,w))
                for e in v["edges"]:
                    lang,word=e["target"];line_ids[lang].add(e["line"]);targets[lang].add((lang,word))
    print("SOURCE_REQUIREMENTS",len(pairs),len(paths),{l:len(v) for l,v in line_ids.items()},flush=True)
    by={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures={l:pool.submit(collect,editions/f"{l}.gz",pins[l][1],v,targets[l]) for l,v in line_ids.items()}
        for l,f in futures.items():
            by[l]=f.result();print("REPLAYED",l,len(by[l][0]),flush=True)
    counts=Counter();out=[]
    for q,l,w,h,p,v in paths:
        edges=v["edges"]; previous=None; continuity=[]
        for e in edges:
            lang,word=e["target"]; url,pin=pins[lang]
            source=tuple(e["source"]); target=tuple(e["target"])
            if previous is not None and source!=previous:raise ValueError("discontinuous stored route")
            previous=target
            raw,a=by[lang][0][e["line"]]
            if ((e["url"],e["edition"],e["sha256"],e["pos"])!=(url,"enwiktionary",raw,a["pos"])
                 or target!=source_key(a["lang_code"],a["word"])):
                raise ValueError(f"misbound witness {h}/{e}")
            opts=[(r,*source_key(donor,title)) for r,donor,title in operands(a["etymology_templates"][e["slot"]],lang,True) if donor and title]
            if (e["relation"],*source) not in opts:raise ValueError("stored relationship absent at source slot")
            heads=by[lang][1][target]
            mine=next(x for x in heads if x["line"]==e["line"])
            alternatives=[x for x in heads if x["line"]!=e["line"] and x["lexical_slots"]]
            continuity.append({"sha256":raw,"slot":e["slot"],"target":target,
                "line":e["line"],"pos":e["pos"],"relation":e["relation"],
                "source":source,"article_lexical_slots":mine["lexical_slots"],"lexical_alternatives":alternatives})
        if continuity[-1]["article_lexical_slots"]!=p["lexical_slots"]:raise ValueError("terminal reading drift")
        intermediate=continuity[:-1]
        if any(not e["article_lexical_slots"] for e in intermediate):
            lane="intermediate_article_has_no_independent_lexical_reading"
        elif any(len(e["article_lexical_slots"])!=1 or e["lexical_alternatives"] for e in intermediate):
            lane="intermediate_lexeme_or_sense_binding_still_needed"
        elif len(p["lexical_slots"])!=1 or continuity[-1]["lexical_alternatives"]:
            lane="terminal_lexeme_or_sense_binding_still_needed"
        else:
            lane="article_chain_unique_heads_current_boundary_pending"
        counts[len(edges),lane]+=1
        out.append({"query":q,"language":l,"word":w,"witness_sha256":h,"anchor_node":v["anchor_node"],
            "lane":lane,"articles":continuity,"membership_status":"insufficient","no_membership_inferred":True})
    receipt={"status":"per_edge_article_replay_not_family_membership","paths":len(paths),"pairs":len(pairs),
        "raw_source_requests":{l:len(v) for l,v in line_ids.items()},
        "source_pins":{l:pins[l][1] for l in line_ids},
        "depth_by_lane":[[k[0],k[1],v] for k,v in sorted(counts.items())],
        "uncompressed_sha256":dump(work/"multihop-reopened-articles.jsonl.gz",out),
        "production_changed":False,"effective_membership_changed":False}
    (work/"multihop-reopened-articles-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions","diagnostic"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions,a.diagnostic)
