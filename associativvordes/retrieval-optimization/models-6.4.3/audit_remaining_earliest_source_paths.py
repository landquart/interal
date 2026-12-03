"""Inventory failed formative routes by exact archival reading and available source gate."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import gzip,json
from inventory_model_frequency_scopes import dump,digest,sql,MEMBER_LOCK
from bind_direct_archive_formations import readings,POS
from prioritize_model_ranking_blockers import ELIGIBLE

FIRST="earliest_model_documentation_needed"
DIRECT="direct_dated_formation_bound_to_archive_base_and_target"
CLASSES={
 "independent_directed_classical_chain_on_exact_native_scope":"directed_classical_path_without_adjudicated_first_role",
 "independent_single_historical_head":"classical_donor_requires_independent_parent_or_role",
 "multiple_classical_homographs":"named_ancient_donor_homography",
 "not_in_exact_classical_edition":"named_donor_absent_from_pinned_edition",
 "classical_route_marked_alternative_or_comparison":"explicit_hedge_or_comparison_not_donor",
 "explicit_classical_edge_but_remaining_donor_clause_unlinked":"historical_native_clause_not_fully_linked",
 "exact_native_slot_without_structured_latin_donor":"exact_reading_without_structured_ancient_donor",
}
def locked(w,name,rec,key):
    b=gzip.decompress((w/name).read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/rec).read_text())[key]:raise ValueError(("different source edition",name))
    return {r.get("scope",r.get("archive_id",r.get("old_model"))):r for r in map(json.loads,b.splitlines())}
def run(w,member):
    if digest(member)!=MEMBER_LOCK:raise ValueError("pinned archive overlay changed")
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    c=locked(w,"classical-model-route-census.jsonl.gz","classical-model-route-receipt.json","scope_inventory_sha256")
    a=locked(w,"archive-model-direct-route-audit.jsonl.gz","archive-first-formation-receipt.json","all_scopes_sha256")
    g=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    options=locked(w,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
    with sql(member) as db:
        positions={f"et11:membership:{i.rsplit(':',1)[-1]}":POS.get(pos.lower())
                   for i,pos in db.execute("select id,pos from archive_evidence")}
    decomposed=Counter()
    pending={p for r in g.values() for p in r["scopes_awaiting_current_formative_proof"]}
    choices=Counter();lang=Counter();state=Counter();cohort=defaultdict(lambda:Counter())
    for k in sorted(pending):
        q=x[k]
        if q["authority"] not in ELIGIBLE or q["documented_model"]:raise ValueError(("invalid actual blocker",k))
        cl=c.get(k,{});native=a.get(k,{}).get("source_route_state");st=cl.get("status")
        if any(p and p["word"]!=q["word"] for p in (c.get(k),a.get(k))):
            raise ValueError(("historical intake identity drift",k))
        why=("exact_explicit_native_first_route_needs_independent_reconciliation" if native==DIRECT else
            "competing_direct_current_formative_analyses" if native=="competing_direct_formation_analyses" else
            CLASSES.get(st,"archive_gloss_not_uniquely_rebound_to_current_primary_dictionary"))
        if st is None or st=="no_confirmed_archival_source_scope":
            why="legacy_archive_authority_without_current_source_binding"
        if st not in set(CLASSES)|{"no_unique_native_article_slot","no_confirmed_archival_source_scope",None}:
            raise ValueError(("unrecognized earlier classification",k,st))
        if why=="archive_gloss_not_uniquely_rebound_to_current_primary_dictionary":
            o=options[k]["article_options"]; p=positions.get(k)
            compatible=[h for h in o if h["pos"]==p and readings(h)]
            if not o:det="no_exact_head_in_pinned_edition"
            elif not compatible:det="pinned_head_lacks_archived_lexical_POS"
            elif len(compatible)>1:det="same_POS_multiple_article_ancestries_require_resolution"
            elif len(readings(compatible[0]))>1:det="one_exact_POS_article_multiple_sense_slots_need_binding"
            else:det="one_exact_POS_article_one_lexical_sense_nonidentical_archive_gloss"
            decomposed[q["language"],det]+=1
        f=q["family"];l=q["language"]; choices[why]+=1
        lang[l,why]+=1;state[native or "no_direct_audit_row",st or "no_classical_audit_row"]+=1
        cohort[f][why]+=1
    blocked=sum(r["first_actual_blocker"]==FIRST for r in g.values())
    if len(pending)!=sum(choices.values()) or sum(r["counts"]["without_first_model"] for r in g.values())!=len(pending):
        raise ValueError("failed to partition unresolved exact scopes")
    p=dict(total_recoverable_scope_inventory=len(pending),archival_groups_with_first_model_initially_open=blocked,
       preceding_snapshot_sha256=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())["scope_sha256"],
       exclusive_route_counts=dict(sorted(choices.items())),by_language=[[l,s,n] for (l,s),n in sorted(lang.items())],
       source_gate_cross_census=[[x,y,n] for (x,y),n in sorted(state.items())],
       detailed_unmatched_gloss_recovery_routes=[[l,s,n] for (l,s),n in sorted(decomposed.items())],
       distinct_families=len(cohort),not_a_new_model_or_admissibility_assessment=True,
       no_cross_sense_frequency_reuse=True,production_changed=False)
    q=[dict(family=k,unresolved_scopes=sum(v.values()),by_state=dict(sorted(v.items()))) for k,v in sorted(cohort.items())]
    name="stage643-unbound-historical-readings-source-gates"
    p["aggregate_multilingual_family_metadata_sha256"]=dump(w/(name+".jsonl.gz"),q)
    (w/(name+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--member",type=Path,required=True);a=p.parse_args();run(a.work,a.member)
