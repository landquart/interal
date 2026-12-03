"""Reconcile parallel work against the exact published frontier; no grants."""
import argparse, gzip, hashlib, json, pathlib, unicodedata
from collections import Counter
from plan_stage643_shared_formation_graph import plan
from prioritize_stage643_complete_source_bundles import bundle

HERE = pathlib.Path(__file__).parent
def read(name, field="output_sha256"):
    raw = gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
    rec = json.loads((HERE/(name+"-receipt.json")).read_text())
    if hashlib.sha256(raw).hexdigest()!=rec[field]:
        raise ValueError("published source digest mismatch: "+name)
    return list(map(json.loads,raw.splitlines()))
def norm(word):
    return unicodedata.normalize("NFC",word).casefold().strip()
def audit():
    p=json.loads((HERE/"stage643-parallel-recovery-checkpoint-20261203.json").read_text())
    t=read("stage643-earliest-formation-blocker-source-triage")
    r=read("cross-source-model-frontier-ranking")
    f=read("stage643-frequency-evidence-target-plan")
    graph, stats=plan(t)
    bundles,_=bundle(graph,t)
    by_model={x["model"]:x for x in r}
    states=Counter({"unmatched":0,"already_clear":0,"still_open":0})
    for x in f:
        if not x.get("proof_target_options"):continue
        row=by_model.get(x["model"],{})
        candidate=next((c for c in row.get("observed_outside_candidates",[]) if c["key"]==norm(x["word"]) and any(o["POS"]==x["POS"] and norm(o["word"])==norm(x["word"]) for o in c["observations"])),None)
        states["unmatched" if candidate is None else "still_open" if candidate["can_overtake_current_floor"] else "already_clear"]+=1
    expected=p["receipt"]
    assert dict(states)==expected["source_category_questions"]
    assert len(t)==expected["archive_groups_formation_blocked"]
    assert len(r)==expected["working_models"]
    links=json.loads((HERE/"membership-documentary-links-20261203.json").read_text())
    assert len(links)==expected["documentary_membership_rows"]
    assert {(x["family"],x["language"],x["word"]) for x in links if x["documentary_verdict"]=="support"}=={tuple(x[:3]) for x in p["spelling_caps"]}
    assert len(p["conditional_comparisons"])==expected["conditional_comparisons"]
    for row in p["conditional_comparisons"]:
        model=by_model[row["model"]]
        assert (model["family"],model["language"])==("et11:family:"+row["family"],row["language"])
        assert model["verified_floor"]==row["incumbent_lower_F"]
        assert row["strict_spelling_screen"]==(not row["incumbent_spelling"] and not row["editorial_or_unresolved_raw"] and row["spelling_upper_F"]<row["incumbent_lower_F"])
    assert sum(x["strict_spelling_screen"] for x in p["conditional_comparisons"])==expected["strict_spelling_screens"]
    scopes={a["scope"]:(g,a) for g in t if not g["contains_uninspected_non_development_scope"] for a in g["pending_development_readings"]}
    for x in p["formation_proposals"]:
        g,a=scopes[x["archive_id"]]
        assert (g["family"],g["language"],a["word"],a["archival_POS"],a["exact_literal_slots"])==(x["family"],x["language"],x["word"],x["POS"],[x["exact_recipient_locus"]])
        assert x["membership_unchanged"] and x["frequency_not_copied"]
    assert expected["canonical_models_added"]==expected["final_representatives_added"]==0
    assert not expected["production_changed"] and not expected["independent_test_used"]
    return dict(graph=stats,complete_source_bundles=len(bundles),one_lookup_bundles=sum(len(b["ranked_source_lookups"])==1 for b in bundles),single_category_questions=dict(states),formation_proposals=len(p["formation_proposals"]),conditional_comparisons=len(p["conditional_comparisons"]),strict_spelling_screens=expected["strict_spelling_screens"],no_canonical_changes=True)
if __name__=="__main__":
    print(json.dumps(audit(),ensure_ascii=False,sort_keys=True,indent=2))
