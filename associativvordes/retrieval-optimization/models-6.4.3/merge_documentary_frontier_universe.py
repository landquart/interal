"""Union direct and transitive exact-source routes before comparing observed competitors."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from scan_all_documented_model_neighbors import norm

def locked(root,label):
    b=gzip.decompress((root/(label+".jsonl.gz")).read_bytes())
    q=json.loads((root/(label+"-receipt.json")).read_text())
    if sha256(b).hexdigest()!=q["output_sha256"]:raise ValueError("reverse receipt mismatch "+label)
    return list(map(json.loads,b.splitlines())),q
def run(w,base,member,direct):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("changed archive membership layer")
    ds,dp=locked(direct,"all-documented-model-reverse-neighbors")
    ts,tp=locked(w,"transitive-documented-model-neighbors")
    bound=list(map(json.loads,gzip.decompress((w/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines()))
    families={x["documented_model"]:x["family"] for x in bound if x["documented_model"]}
    routes=defaultdict(set)
    with sql(base) as db,sql(member) as over:
        for f,l,wrd in db.execute("SELECT family,language,word FROM archival_diagnostic"):
            routes[f,l,norm(wrd)].add("archive")
        for f,l,wrd in db.execute("SELECT query,language,word FROM proposal"):
            routes[f.replace(":element:",":family:"),l,norm(wrd)].add("previous_proposal")
        for f,l,wrd in over.execute("SELECT query,language,word FROM added_search_pair"):
            routes[f.replace(":element:",":family:"),l,norm(wrd)].add("new_proposal")
    idx={(x["model"],x["word"],x["pos"]):x for x in ds}
    states=Counter()
    for r in ts:
        k=r["model"],r["word"],r["pos"]; f=families[r["model"]]; l=r["language"]
        states["matched_direct_and_transitive" if k in idx else "only_in_recursive_or_classical_alias_scan"]+=1
        if k not in idx:
            idx[k]=dict(model=k[0],word=k[1],pos=k[2],language=l,family=f,
                        saved_routes=sorted(routes[f,l,norm(k[1])]),
                        exact_dictionary_loci=[],
                        existing_spelling_F_not_lexical=None,
                        accepted_membership=False,model_assignment=None,
                        model_pool_certified=False,representative=None)
        if idx[k]["family"]!=f or idx[k]["language"]!=l:
            raise ValueError("an unrelated model entered the competitor pool")
        # Other-language / exact local donor source equality is only a lead.
        if r["assigned_family_membership"] or r["assigned_model"]:raise ValueError("changed normative scope")
        idx[k]["transitive_documentary_loci"]=r["raw_edges"]
        idx[k]["shortest_explicit_route_hops"]=r["shortest_explicit_route_hops"]
    for r in idx.values():
        if not r.get("transitive_documentary_loci"):states["direct_only_already_seeded_or_gate_different"]+=1
    merged=[x for _,x in sorted(idx.items())]
    out=dict(all_explicit_discovery_routes=len(merged),discovery_by_gate=dict(states),
             fixed_dictionary_editions=tp["fixed_language_editions"],documented_models_screened=tp["scanned_models"],
             novel_normative_memberships=0,production_changed=False,
             model_pools_closed=0,direct_sha256=dp["output_sha256"],transitive_sha256=tp["output_sha256"],
             output_sha256=dump(w/"all-documented-model-reverse-neighbors.jsonl.gz",merged))
    (w/"all-documented-model-reverse-neighbors-receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(out,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","direct"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.direct)
