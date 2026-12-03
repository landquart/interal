"""Classify every active development formation blocker by the next missing source check."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
from bind_direct_archive_formations import POS,normal,readings
from compile_registry_extension_donor_batches import donor_templates
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql

OUT="stage643-earliest-formation-blocker-source-triage"
OUTSTANDING="stage643-exclusive-outstanding-evidence"
SOURCE="archive-model-article-options"
ORDER=(
    "native_article_search_needed",
    "archived_POS_requires_original_reconciliation",
    "no_eligible_native_article_for_archived_POS",
    "native_article_has_no_historical_formation_clue",
    "one_or_more_native_readings_need_manual_gloss_link",
    "multiple_literal_gloss_slots_need_disambiguation",
    "exact_literal_slot_needs_independent_historical_check",
    "literal_slot_and_historical_head_need_parent_confirmation",
    "literal_slot_and_explicit_classical_parent_ready_for_assessment",
)

def run(w,native,member):
    if digest(member)!=MEMBER_LOCK:raise ValueError("archive source pin changed")
    groups={g["old_model"]:g for g in locked(w,OUTSTANDING+".jsonl.gz",OUTSTANDING+"-receipt.json","output_sha256")
            if g["first_actual_blocker"]=="earliest_model_documentation_needed"}
    pool={r["id"]:r["input_partition"] for g in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
          for r in g["archive_scope_rows"]}
    dev={}
    excluded=0
    for g in groups.values():
        for i in g["scopes_awaiting_current_formative_proof"]:
            if pool[i]=="development":dev[i]=g
            else:excluded+=1
    native_options={r["archive_id"]:r for r in locked(native,SOURCE+".jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
                    if r["archive_id"] in dev}
    chains={r["archive_id"]:r for r in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
            if r["archive_id"] in dev}
    signed={r["scope"]:r for r in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
            if r["scope"] in dev}
    with sql(member) as conn:
        old_pos={("et11:membership:"+i):p for i,p in conn.execute("SELECT id,pos FROM archive_evidence")
                 if "et11:membership:"+i in dev}
    by_group=defaultdict(list)
    by_reason=Counter()
    for i,g in sorted(dev.items()):
        s=signed[i]
        n=native_options.get(i)
        loc=[];hits=[];donors=set();story=0;reason=ORDER[0]
        if n is not None:
            if (n["family"],n["language"],n["word"],n["lexeme"],n["sense"])!=(s["family"],s["language"],s["word"],s["lexeme"],s["sense"]):
                raise ValueError("source candidates must be keyed to exact development readings")
            pos=POS.get((old_pos.get(i) or "").lower())
            if pos is None:reason=ORDER[1]
            elif n["article_options"]:
                reason=ORDER[2]
                for a in n["article_options"]:
                    if a["pos"]!=pos:continue
                    slots=readings(a)
                    if not slots:continue
                    ident=[a["pin"],a["line"],a["raw_sha256"]]
                    loc.append([ident,[v["slot"] for v in slots]])
                    gloss=normal(s["gloss"] or "")
                    hits.extend([*ident,v["slot"]] for v in slots if gloss and gloss in {normal(x) for x in v["glosses"]})
                    if a.get("etymology_text") or a.get("etymology_templates"):story+=1
                    donors.update(donor_templates(a,s["language"]))
                if loc:
                    if not story:reason=ORDER[3]
                    elif not hits:reason=ORDER[4]
                    elif len(hits)>1:reason=ORDER[5]
                    elif i not in chains or not chains[i]["classical_chain"]:reason=ORDER[6]
                    else:
                        h=hits[0]
                        k=chains[i]
                        if (k["native_locus"]!=[h[0],h[1],h[3],h[2]] or k["model_assigned"] or k["membership_changed"]):
                            raise ValueError("the independent route does not match the one literal native reading")
                        reason=(ORDER[8] if k["status"]=="independent_directed_classical_chain_on_exact_native_scope"
                                else ORDER[7])
        by_group[g["old_model"]].append(dict(scope=i,word=s["word"],archival_POS=old_pos.get(i),next_source_check=reason,
                    native_article_pointers=loc,exact_literal_slots=hits,explicit_donor_lookup_hints=sorted(donors)))
        by_reason[reason]+=1
    counts=Counter();out=[]
    for k,g in groups.items():
        rows=by_group[k]
        seen={r["scope"] for r in rows}
        if seen!=set(g["scopes_awaiting_current_formative_proof"])&dev.keys():
            raise ValueError("development blocker scope census changed")
        primary=("contains_uninspected_non_development_scope" if len(rows)!=len(g["scopes_awaiting_current_formative_proof"])
                 else min((r["next_source_check"] for r in rows),key=ORDER.index))
        counts[primary]+=1
        if rows:
            out.append(dict(archival_group=k,language=g["language"],family=g["family"],primary_next_source_check=primary,
                pending_development_readings=rows,contains_uninspected_non_development_scope=len(rows)!=len(g["scopes_awaiting_current_formative_proof"]),
                prior_positive_lexical_F_floor=g["best_positive_documented_F_floor"],hypotheses_only=True))
    out.sort(key=lambda g:(-next((i for i,p in enumerate(ORDER) if p==g["primary_next_source_check"]),-1),
                          len(g["pending_development_readings"]),-g["prior_positive_lexical_F_floor"],g["archival_group"]))
    r=dict(first_formation_groups_total=len(groups),development_scopes_triaged=len(dev),uninspected_other_partition_scopes=excluded,
           development_counts_by_next_check=dict(by_reason),group_counts_by_most_difficult_required_check=dict(counts),
           native_snapshot_provenance=json.loads((native/"archive-model-article-receipt.json").read_text())["uncompressed_sha256"],
           scope_ids_reviewed_only_in_development=True,protected_validation_labels_accessed=False,
           closure_claims=0,normative_changes=0,production_changed=False,output_sha256=dump(w/(OUT+".jsonl.gz"),out))
    (w/(OUT+"-receipt.json")).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","member"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.member)
