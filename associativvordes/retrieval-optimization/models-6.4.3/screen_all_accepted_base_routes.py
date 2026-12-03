"""Corpus-scale second derivation pass from exact Tёma-project working base scopes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip,json
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from scan_all_documented_model_neighbors import scan,norm
def run(work,base,overlay,editions):
    if (digest(base),digest(overlay))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("snapshot changed")
    join=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((work/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=join["scope_sha256"]:raise ValueError("scope evidence changed")
    rows=list(map(json.loads,b.splitlines()))
    anchors=defaultdict(lambda:defaultdict(set));bases=defaultdict(list)
    for x in rows:
        if x["role"]!="base" or x["authority"] not in {"exact_confirmed_archive_scope","owner_accepted","prior_owner_working_scope"}:continue
        l,f,w=x["language"],x["family"],x["word"]
        anchors[l][l,norm(w)].add(f);bases[f,l,norm(w)].append([x["scope"],x["lexeme"],x["sense"],w])
    cov=json.loads((work.parent/"interal642"/"six-edition-head-reopening-receipt.json").read_text())["by_language"]
    pins={f[0]:f[3] for line in (editions/"sources.tsv").read_text().splitlines() if (f:=line.split("\t"))}
    previous=defaultdict(set)
    want={f for (f,_,_) in bases}
    for x in rows:previous[x["family"],x["language"],norm(x["word"])].add("archive")
    with sql(base) as d,sql(overlay) as o:
        for q,l,w in d.execute("SELECT query,language,word FROM proposal"):
            f=q.replace("et11:element:","et11:family:")
            if f in want:previous[f,l,norm(w)].add("previous_proposal")
        for q,l,w in o.execute("SELECT query,language,word FROM added_search_pair"):
            f=q.replace("et11:element:","et11:family:")
            if f in want:previous[f,l,norm(w)].add("new_proposal")
    out=[];summary={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        tasks={l:pool.submit(scan,l,editions/(l+".gz"),pins[l],cov[l]["source_lines"],dict(anchors[l])) for l in sorted(pins)}
        for l,rs in tasks.items():
            n,data=rs.result();counts=Counter()
            for (f,w,p),slots in sorted(data.items()):
                routes=sorted(previous.get((f,l,norm(w)),[]))
                heads={key for slot in slots for _,loc,term,step,_ in slot[3] if (key:=(f,loc,term)) in bases}
                if not heads:continue
                counts["ordinary_documentary_word_pos_leads"]+=1
                counts["outside_archive"]+=int("archive" not in routes)
                counts["outside_prior_and_current_routes"]+=int(not routes)
                out.append({"family":f,"language":l,"word":w,"pos":p,"archive_base_scopes":[x for k in sorted(heads) for x in bases[k]],
                    "source":pins[l],"loci":slots,"saved_routes":routes,"first_formation_bound_to_exact_reading":False,
                    "accepted_new_membership":False,"model_core_certified":False})
            summary[l]={"source_rows":n,"exact_eligible_base_scopes":sum(len(x) for (f,t,w),x in bases.items() if t==l),**counts}
            print(l,summary[l],flush=True)
    receipt={"distinct_family_ids_with_bound_archive_base":len(want),"eligible_base_scopes":sum(len(v) for v in bases.values()),
             "by_language":summary,"finite_lead_rows":len(out),"new_memberships":0,"final_representatives":0,
             "production_changed":False,"output_sha256":dump(work/"all-accepted-base-dictionary-routes.jsonl.gz",out)}
    (work/"all-accepted-base-dictionary-routes-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","overlay","editions"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work.resolve(),a.base,a.overlay,a.editions)
