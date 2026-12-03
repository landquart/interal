"""Prioritize new direct candidate routes without conferring memberships or models."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from hashlib import sha256
import gzip,json,math
from pathlib import Path
from inventory_model_frequency_scopes import digest,dump
from replay_raw_ipm_sources import broad,norm
from review_frequency_model_frontier import recalc

def run(work,repo):
    p=json.loads((work/"all-accepted-base-dictionary-routes-receipt.json").read_text())
    a=gzip.decompress((work/"all-accepted-base-dictionary-routes.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=p["output_sha256"]:raise ValueError("base-route receipts different")
    targets=[z for x in a.splitlines() if not (z:=json.loads(x))["saved_routes"]]
    wants=defaultdict(set)
    for z in targets:wants[z["language"]].add(broad(z["word"]))
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if s["language"] in wants}
    spelling_hits=defaultdict(list)
    for s,r in cfg.items():
        file=repo/"frequency lists"/s
        if digest(file)!=r["sha256"]:raise ValueError("frozen raw frequency input drift")
        for rank,a in json.loads(file.read_bytes()).items():
            (w,ipm),=a.items()
            if (z:=broad(w)) in wants[r["language"]]:spelling_hits[s,z].append((rank,w,ipm))
    records=[];c=Counter()
    for z in targets:
        l,w=z["language"],z["word"];stem=broad(w);src=[];visible=[];x=Counter()
        for s,r in cfg.items():
            if r["language"]!=l:continue
            h=spelling_hits[s,stem]; exact=[r for r in h if norm(r[1])==norm(w)]
            upper=math.fsum(v for _,_,v in exact) if exact and len(exact)==len(h) else None
            src.append(dict(source=s,ipm=[0,upper]))
            if exact:visible.append((s,exact))
        for _,_,_,specific in z["loci"]:
            for _,_,_,relation,other in specific:x[relation]+=1
        a,_=recalc(src,cfg)
        if not visible:state="no_positive_exact_approved_spelling_observation"
        elif any(t[3] in {"suffix","prefix"} for _,_,_,a in z["loci"] for t in a):
            state="positive_approved_spelling_on_explicit_derivational_edge"
        else:state="positive_spelling_only_compound_or_other_unbound_route"
        c[l,state]+=1
        records.append({**z,"status":state,"exact_approved_spelling_rows":visible,
              "origin_relation_kinds":dict(x),"observed_spelling_F_upper":a[1],
              "does_not_set_lexical_frequency":True,"new_membership":False,"not_a_final_model_assignment":True})
    h=dict(candidates=len(records),coverage_sources=len(cfg),full_source_records=sum(x["records"] for x in cfg.values()),
        status_by_language=[[l,s,n] for (l,s),n in sorted(c.items())],
        selected_representatives=0,production_changed=False,
        output_sha256=dump(work/"new-exact-base-route-frequency-triage.jsonl.gz",records))
    (work/"new-exact-base-route-frequency-triage-receipt.json").write_text(json.dumps(h,indent=2,sort_keys=True)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","repo"):p.add_argument("--"+s,type=Path,required=True)
    z=p.parse_args();run(z.work,z.repo)
