"""Audit the archived single-edge dictionary candidates against their historical seed paths."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256,file_digest
import gzip
import json
from pathlib import Path
import re
import sqlite3
import unicodedata as U
from intake_stage642 import dump

PIN="dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce"
LS_PIN="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
DIRECT={"bor","bor+","lbor","slbor","obor","ubor","inh","inh+","der","der+",
        "borrowed","borrowed_from","learned borrowing","inherited","derived","derived_from"}

def latin(w):
    return "".join(x for x in U.normalize("NFD",w.casefold()) if not U.combining(x)).replace("j","i").replace("v","u")

def ls_forms(path):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=LS_PIN:raise ValueError("classical source not unchanged")
    form=defaultdict(list)
    for x in re.finditer(rb'<entryFree\b[^>]*\bid="([^"]+)"[^>]*>.*?</entryFree>',raw,re.S):
        head=re.search(rb'<orth lang="la" extent="full">([^<]+)</orth>',x[0])
        if head:
            word=head[1].decode();key=latin(word)
            if not key.isalpha():continue
            form[key].append({"entry_id":x[1].decode(),"form":word,"sha256":sha256(x[0]).hexdigest()})
    return form

def pinned_db(path,pin=None):
    if pin:
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=pin:raise ValueError(f"{path.name} checksum mismatch")
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def parent_trace(chain,q,node):
    out=[]
    visited=set()
    while node not in visited:
        visited.add(node)
        row=chain.execute("SELECT predecessor,edge,depth FROM witness WHERE query=? AND node=?",(q,node)).fetchone()
        if row is None:raise ValueError(f"unbound anchor {q}/{node}")
        pred,edge,depth=row
        if depth==0:
            s=chain.execute("SELECT proof FROM seed WHERE query=? AND node=?",(q,node)).fetchone()
            if s is None or pred is not None or edge is not None:raise ValueError("bad root witness")
            l,w=chain.execute("SELECT language,word FROM node WHERE id=?",(node,)).fetchone()
            return {"seed_node":node,"seed_language":l,"seed_word":w,"seed_source":json.loads(s[0]),"historical_edges":out[::-1]}
        a=chain.execute("SELECT source,target,kind,edition,line,raw_sha256,slot FROM edge WHERE id=?",(edge,)).fetchone()
        if a is None or a[:2]!=(pred,node):raise ValueError("broken witness direction")
        out.append({"edge":edge,"rel":a[2],"edition":a[3],"line":a[4],"sha256":a[5],"slot":a[6]})
        node=pred
    raise ValueError("cycle in stored witness")

def run(work,chain,lewis):
    lex=ls_forms(lewis)
    p=work/"rebound-graph-evidence-12059.jsonl.gz"; data=gzip.decompress(p.read_bytes())
    proof=json.loads((work/"rebound-graph-evidence-receipt.json").read_text())
    if sha256(data).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("graph evidence checksum mismatch")
    out=[];stats=Counter()
    with pinned_db(chain,PIN) as c,pinned_db(work/"experimental-evidence.sqlite") as db:
        for r in map(json.loads,data.splitlines()):
            one=[p for p in r["source_options"] if p["parent_graph_witness"] and p["parent_graph_witness"][1]==1 and p["lexical_slots"]]
            if not one:continue
            q,l,w=(r[k] for k in ("query","language","word"))
            bind=one[0]; h=bind["parent_graph_witness"][0]
            raw,=db.execute("""SELECT payload FROM search_evidence WHERE query=? AND language=? AND word=?
                           AND layer='full_english_edition' AND witness_sha=?""",(q,l,w,h)).fetchone()
            v=json.loads(raw);e,=v["edges"]
            if e["target"]!=[l,w] or (e["sha256"],e["line"])!=(bind["raw_sha256"],bind["line"]):raise ValueError("lost exact article endpoint")
            this=c.execute("SELECT language,word FROM node WHERE id=?",(v["anchor_node"],)).fetchone()
            if this!=tuple(e["source"]):raise ValueError("historical donor not same as parent node")
            s=parent_trace(c,q,v["anchor_node"])
            readings=lex.get(latin(this[1]),()) if this[0]=="la" else ()
            if e["relation"].removeprefix("ety:") not in DIRECT:
                lane="composition_template_needs_component_boundary"
            elif this[0]!="la":
                lane="greek_lexical_head_needs_independent_historical_authority"
            elif not readings:
                lane="no_exact_independent_latin_head"
            elif len(readings)>1:
                lane="historical_homograph_needs_disambiguation"
            elif len(bind["lexical_slots"])!=1:
                lane="multiple_modern_readings_need_exact_binding"
            elif s["historical_edges"]:
                lane="independent_historical_head_found_but_ancestral_chain_still_needed"
            elif latin(w)==latin(this[1]) and bind["pos"] not in {"name","proper noun","character","prefix","suffix","phrase"}:
                lane="fully_retained_borrowed_spelling_reviewable"
            else:
                lane="documented_donor_needs_current_boundary_evidence"
            stats[l,lane]+=1
            out.append({"query":q,"language":l,"word":w,"boundary_lane":lane,"donor":{"language":this[0],"word":this[1],"classical_entries":list(readings)},
                        "modern_source_scope":bind,"source_chain":s,"relation":e["relation"],"published_membership_changed":False})
    if len(out)!=1034:raise ValueError("unexpected one-hop census")
    report={"scope":"final exact one-edge article cases, prior historical route traced separately","rows":len(out),
      "distribution":[list(k)+[v] for k,v in sorted(stats.items())],
      "total_by_lane":dict(Counter(r["boundary_lane"] for r in out)),
      "uncompressed_sha256":dump(work/"one-hop-historical-donor-review-1034.jsonl.gz",out),
      "status":"bound_historical_paths_ready_for_finite_review_no_admission","production_changed":False}
    (work/"one-hop-historical-donor-review-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","chain","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.chain,a.lewis)
