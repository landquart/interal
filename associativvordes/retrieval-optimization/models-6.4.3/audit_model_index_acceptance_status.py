"""Independent coverage census and exact status, never a false acceptance certificate."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql

def rows(work,path,checksum):
    b=gzip.decompress((work/path).read_bytes())
    if sha256(b).hexdigest()!=checksum:raise ValueError(f"schema input drift in {path}")
    return list(map(json.loads,b.splitlines()))

def run(work,base,member,repo):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("frozen analysis inputs changed")
    join=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    a=rows(work,"integrated-model-scope-evidence.jsonl.gz",join["scope_sha256"])
    groups=rows(work,"integrated-archived-model-frontiers.jsonl.gz",join["pool_sha256"])
    index={r["scope"]:r for r in a}; gmap=defaultdict(list); protected=0
    with sql(base) as d,sql(member) as m:
        kinds={i:kind for i,kind in d.execute("SELECT id,kind FROM query_metadata")}
        frozen={i:(l,w,x,s,split,model) for i,l,w,x,s,split,model in d.execute(
                 "SELECT id,language,word,lexeme_id,sense_id,split,model_id FROM archival_diagnostic")}
        specs=json.loads((repo/"audit/associative-index-stage-5.5/final-receipt.json").read_text())
        owners={i for i, in m.execute("SELECT id FROM owner_boundary_resolution")}
        if len(owners)!=6 or not owners<=index.keys():raise ValueError("lost exact current owner decisions")
        doc={i.rsplit(":",1)[-1]:json.loads(b).get("archived_model") for i,b in m.execute(
             "SELECT id,document_json FROM archive_evidence")}
        protected=d.execute("SELECT count(*) FROM owner_confirmed_membership").fetchone()[0]

    by=Counter(); delta=Counter()
    ids=set()
    for g in groups:
        f,l,k=g["family"],g["language"],g["old_model"]
        kind=kinds.get(f.replace(":family:",":element:",1),"unspecified_archival_type")
        c=g["all_archived_scopes_retained"]
        for i in c:
            if i in ids or index[i]["old_model"]!=k:raise ValueError("lost or duplicated member")
            ids.add(i)
        by[l,kind,"pools"]+=1
        by[l,kind,"active_earlier_scopes"]+=len(c)
        by[l,kind,"documented_first_components"]+=sum(index[x]["documented_first_component"] is not None for x in c)
        by[l,kind,"lexical_frequency_bounds"]+=sum(index[x]["frequency_F"] is not None for x in c)
        by[l,kind,"certified_complete_pools"]+=int(g["model_pool_closed"])
        by[l,kind,"certified_representatives"]+=int(g["final_representative"] is not None)
    for x in a:
        w=x["scope"];l,word,lex,sense,split,k=frozen[w]
        if (x["language"],x["word"],x["lexeme"],x["sense"])!=(l,word,lex,sense):raise ValueError("scope identity drift")
        old=doc.get(w.rsplit(":",1)[-1]); new=x["documented_model"]
        if old and new:gmap[l,x["family"],split].append((w,old,new))
    for (l,f,split),r in sorted(gmap.items()):
        for (_,old_a,new_a),(_,old_b,new_b) in combinations(r,2):
            if old_a==old_b and new_a==new_b:label="same_group_both_definitions"
            elif old_a!=old_b and new_a!=new_b:label="different_in_both_definitions"
            elif old_a==old_b:label="old_conflation_on_documented_pair"
            else:label="old_split_on_documented_pair"
            delta[l,split,label]+=1
    freeze=next((v for v in specs.values() if isinstance(v,dict) and "independentTest" in v),{})
    floor=json.loads((work/"model-frequency-frontier-priorities-receipt.json").read_text())
    output={"rows":len(a),"full_model_pools":len(groups),"old_active_model_scopes":len(ids),
      "current_documented_first_component_scopes":join["scopes_with_documented_first_component"],
      "exact_lexical_frequency_scopes":join["scopes_with_exact_lexical_frequency"],
      "complete_pools":sum(g["model_pool_closed"] for g in groups),"globally_certified_representatives":join["final_representatives"],
      "scope_retention_audit":{"archive_scope_identity_preserved":len(a)==len(frozen),"owner_overlays_preserved":len(owners),
                               "separate_prior_owner_catalogue_preserved":protected},
      "per_scope_language_type_status":[[l,t,s,n] for (l,t,s),n in sorted(by.items())],
      "legacy_pair_comparisons_not_independent_accuracy":[[l,k,s,n] for (l,k,s),n in sorted(delta.items())],
      "strict_F_ranking_exclusions_in_research":floor["bounded_out_scope_model_pairs"],
      "independent_test_inherited_freeze_present":bool(freeze),
      "independent_test_authorized_by_frozen_gate":freeze.get("independentTest",{}).get("authorized"),
      "independent_scientific_test_used":False,"production_changed":False,
      "acceptance":"blocked_by_unclosed_model_inventory_and_frequency_scope_ambiguity"}
    (work/"experimental-model-index-acceptance-audit.json").write_text(json.dumps(output,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in output.items() if k not in ("per_scope_language_type_status","legacy_pair_comparisons_not_independent_accuracy")},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.repo)
