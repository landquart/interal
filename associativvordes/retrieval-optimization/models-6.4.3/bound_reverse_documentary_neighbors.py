"""Reopen exact frozen corpus spelling lanes for finite reverse-search outputs."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
import gzip,json,math
from hashlib import sha256
from pathlib import Path
from replay_raw_ipm_sources import broad,norm
from review_frequency_model_frontier import recalc
from inventory_model_frequency_scopes import dump
from frequency_source_spelling_cache import wanted_source_rows
def raw(work,name):
    return gzip.decompress((work/name).read_bytes())
def go(work,repo,spelling_cache=None):
    r=json.loads((work/"all-documented-model-reverse-neighbors-receipt.json").read_text())
    a=raw(work,"all-documented-model-reverse-neighbors.jsonl.gz")
    if sha256(a).hexdigest()!=r["output_sha256"]:raise ValueError("changed reverse search")
    candidates=[x for x in map(json.loads,a.splitlines()) if "archive" not in x["saved_routes"]]
    wants=defaultdict(set)
    for x in candidates:wants[x["language"]].add(broad(x["word"]))
    b=raw(work,"model-frequency-frontier-priorities.jsonl.gz")
    cfg=json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]
    data={};lookup={}
    for src in cfg:
        l,i=src["language"],src["id"]
        if not wants[l]:continue
        p=repo/"frequency lists"/i
        if spelling_cache is not None:
            d,hit=wanted_source_rows(spelling_cache,p,src,wants[l])
            print("pinned_spelling_cache_hit",i,hit,flush=True)
        else:
            fb=p.read_bytes()
            if sha256(fb).hexdigest()!=src["sha256"]:raise ValueError("not approved frequency bytes")
            records=json.loads(fb); del fb
            if len(records)!=src["records"]:raise ValueError("wrong frequency counts")
            d=defaultdict(list)
            for rank,row in records.items():
                (w,c),=row.items();k=broad(w)
                if k in wants[l]:d[k].append((rank,w,c))
        data[i]=d;lookup[i]=src
        print(l,i,len(wants[l]),len(d),flush=True)
    bymodel={x["model"]:x for x in map(json.loads,b.splitlines())}
    out=[]
    for x in candidates:
        w,l=x["word"],x["language"]
        desc=[];obs=[]
        for i,v in data.items():
            src=lookup[i]
            if src["language"]!=l:continue
            matches=v.get(broad(w),[])
            exact=[a for a in matches if norm(a[1])==norm(w)]
            possible=[a for a in matches if a not in exact]
            if matches:
                hi=math.fsum(a[2] for a in matches)
                if possible:hi=None # exact lexical spelling/normalization not independently closed
                why="case_or_diacritic_variants_without_closed_lexical_mapping" if possible else "exact_spelling_aggregate"
            elif src["coverage"]=="full":
                hi=0;why="no_spelling_in_documented_full_file_not_zero_lexeme_claim"
            elif src["coverage"]=="truncated":
                hi=src.get("cutoffIpm");why="truncated_source_cutoff_not_absence"
            else:
                hi=None;why="unknown_absence_not_zero"
            obs.append(dict(source=i,ipm=[0,hi]))
            desc.append(dict(source=i,upper_spelling_ipm=hi,exact=exact,other_spelling=possible,state=why))
        F,_=recalc(obs,lookup)
        m=bymodel.get(x["model"],{})
        floor=m.get("verified_positive_F_floor",0) or 0
        out.append({**x,"approved_source_spelling_lanes":desc,"bounded_F":[0,F[1]],
                    "positive_lexical_frequency_proven":False,"model_floor":floor,
                    "cannot_win_this_model_by_bound":F[1]<floor,
                    "positive_membership_awarded":False})
    receipt={"outside_archival_candidate_rows":len(out),
             "source_rows_read":sum(x["records"] for x in lookup.values()),"frequency_sources_reconciled":len(lookup),
             "strict_noncompetitive_leads":sum(x["cannot_win_this_model_by_bound"] for x in out),
             "final_representatives":0,"production_changed":False,
             "output_sha256":dump(work/"outside-model-neighbor-spelling-bounds.jsonl.gz",out)}
    (work/"outside-model-neighbor-spelling-bounds-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","repo"):p.add_argument("--"+s,type=Path,required=True)
    p.add_argument("--spelling-cache",type=Path)
    a=p.parse_args();go(a.work,a.repo,a.spelling_cache)
