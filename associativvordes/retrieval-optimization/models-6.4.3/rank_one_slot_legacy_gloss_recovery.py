"""Rank source-backed translations to check, without treating a spelling or POS as identity."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,re
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,sql,dump
from audit_remaining_earliest_source_paths import locked
from bind_direct_archive_formations import POS,readings
from reopen_classical_model_chains import ALTERNATIVE,direct_latin,latin,read_classical,traverse

def run(w,member,ls):
    if digest(member)!=MEMBER_LOCK:raise ValueError("pinned lexical authority differs")
    snapshots=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    native=locked(w,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
    census=locked(w,"classical-model-route-census.jsonl.gz","classical-model-route-receipt.json","scope_inventory_sha256")
    with sql(member) as db:
        tags={f"et11:membership:{i.rsplit(':',1)[-1]}":POS.get(p.lower())
              for i,p in db.execute("select id,pos from archive_evidence")}
    known=defaultdict(lambda:defaultdict(set))
    for k,x in snapshots.items():
        model=x["documented_model"] or ""
        if ":latin-pivot:" not in model or x["role"]=="base":continue
        p=model.split(":latin-pivot:",1)[1]
        if p.isalpha():known[x["family"]][p].add(x["documented_first_component"])
    ls=read_classical(ls);pending={i for g in old.values() for i in g["scopes_awaiting_current_formative_proof"]}
    lanes=Counter();families=Counter();out=[]
    for i in sorted(pending):
        if census[i]["status"]!="no_unique_native_article_slot":continue
        a=snapshots[i];l=a["language"];f=a["family"]
        if a["documented_model"]:continue
        possible=[u for u in native[i]["article_options"] if u["pos"]==tags.get(i) and readings(u)]
        if len(possible)!=1 or len(readings(possible[0]))!=1:continue
        u=possible[0];reading=readings(u)[0];families[f]+=1
        prose=u["etymology_text"] or ""
        if isinstance(prose,list):prose=" ".join(prose)
        first=direct_latin(u);path=[];pivot={}
        if ALTERNATIVE.search(prose):st="comparison_or_uncertainty_even_if_one_current_slot"
        elif not first:st="no_structured_ancient_donor_for_this_exact_head_POS"
        else:
            path,stop=traverse(ls,first[0]["key"])
            route={first[0]["key"]}|{latin(q["word"]) for q in path}
            route|={i for q in path for i in q["stated_parent_keys"]}
            for s in route:
                if known[f].get(s):pivot[s]=sorted(known[f][s])
            if len(first)>1 and any(u["key"] not in route for u in first[1:]):st="competing_or_unlinked_ancient_mentions"
            elif len(pivot)==1 and sum(map(len,pivot.values()))==1 and path and stop not in ("multiple_classical_homographs","cyclic_or_self_reference"):
                st="one_old_pivot_with_directed_ancestry_check_gloss_in_original_dictionary"
            elif sum(map(len,pivot.values()))>1:st="competing_verified_old_pivots_review_source_roles"
            else:st="named_donor_no_same_family_verified_pivot"
        lanes[l,st]+=1
        out.append(dict(scope=i,language=l,family=f,word=a["word"],lexeme=a["lexeme"],sense=a["sense"],archival_gloss=a["gloss"],
            candidate_current_dictionary_POS=tags[i],candidate_current_glosses=reading["glosses"],
            candidate_current_locus=[u["pin"],u["line"],reading["slot"],u["raw_sha256"]],
            explicit_direct_latin=[j["key"] for j in first],classical_loci=[[j["entry"],j["byte_sha256"]] for j in path],
            possible_known_family_pivots=pivot,review_state=st,
            glossary_proof_still_required=True,changes_to_normative_index=False,production_changed=False))
    p=dict(unique_current_head_POS_single_slot_without_exact_archive_gloss=len(out),different_families=len(families),
        per_language=[[l,s,n] for (l,s),n in sorted(lanes.items())],production_changed=False,
        no_model_or_frequency_or_gloss_assignment=True)
    name="stage643-one-slot-legacy-gloss-recovery-queue"
    p["local_private_candidate_queue_sha256"]=dump(w/(name+".jsonl.gz"),out)
    p["source_formation_snapshot_sha256"]=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())["scope_sha256"]
    (w/(name+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("work","member","lewis"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis)
