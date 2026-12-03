"""Plan deduplicated historical source lookups; edges are hypotheses, never decisions."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json

TRIAGE = "stage643-earliest-formation-blocker-source-triage"
LABEL = "stage643-shared-formation-graph"

def stable(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def plan(groups):
    members, before = {}, {}
    batches = defaultdict(list)
    for group in groups:
        gid = group["archival_group"]
        if gid in members or not group["hypotheses_only"]:
            raise ValueError("duplicate or non-diagnostic archived group")
        members[gid] = set()
        for row in group["pending_development_readings"]:
            scope = row["scope"]
            if scope in before:
                raise ValueError("ambiguous group identity for archive scope")
            before[scope] = gid
            members[gid].add(scope)
            # This branch needs one exact recipient locator. A donor spelling is
            # never a sense/lexeme identity, nor proof of a historical branch.
            slots = row["exact_literal_slots"]
            if len(slots) != 1 or group["contains_uninspected_non_development_scope"]:
                continue
            for lang, head in sorted({tuple(h) for h in row["explicit_donor_lookup_hints"]}):
                batches[(lang, head)].append(dict(
                    scope=scope, archived_group=gid, family=group["family"],
                    language=group["language"], word=row["word"], positional_tag=row["archival_POS"],
                    exact_recipient_article_and_slot=slots[0], required_check=row["next_source_check"]))
    work = []
    for (lang, head), rows in batches.items():
        seen = {r["scope"] for r in rows}
        full = sorted(g for g in {r["archived_group"] for r in rows} if members[g] <= seen)
        work.append(dict(
            historical_lookup={"language": lang, "heading": head}, eligible_recipients=sorted(rows,key=lambda r:r["scope"]),
            conditional_whole_groups=full, languages=len({r["language"] for r in rows}),
            separate_recipient_reading_and_historical_branch_review_required=True, production_changed=False))
    work.sort(key=lambda r:(-len(r["conditional_whole_groups"]),-r["languages"],-len(r["eligible_recipients"]),
                            r["historical_lookup"]["language"],r["historical_lookup"]["heading"]))
    scheduled_scopes = {r["scope"] for batch in work for r in batch["eligible_recipients"]}
    full_groups = {g for batch in work for g in batch["conditional_whole_groups"]}
    baseline = sum(len(batch["eligible_recipients"]) for batch in work)
    return work, dict(
        archive_development_scopes_seen=len(before), archive_groups_seen=len(members),
        development_scopes_with_unique_literal_reading_and_lookup=len(scheduled_scopes),
        development_scopes_not_routed_by_this_strategy=len(before)-len(scheduled_scopes),
        shared_historical_lookup_nodes=len(work),
        shared_nodes_with_multiple_recipient_languages=sum(batch["languages"]>1 for batch in work),
        distinct_groups_potentially_resolvable_from_one_lookup=len(full_groups),
        independent_per_scope_lookup_requests=baseline,
        deduplicated_historical_lookup_requests=len(work),
        avoided_duplicate_requests_if_run_all_edges=baseline-len(work),
        recipient_histogram=dict(sorted(Counter(len(x["eligible_recipients"]) for x in work).items())),
        automatic_membership_or_model_decisions=0, protected_validation_labels_accessed=False,
        production_changed=False)

def run(work):
    raw=gzip.decompress((work/(TRIAGE+".jsonl.gz")).read_bytes())
    rec=json.loads((work/(TRIAGE+"-receipt.json")).read_text())
    if not rec["scope_ids_reviewed_only_in_development"] or rec["protected_validation_labels_accessed"] or sha256(raw).hexdigest()!=rec["output_sha256"]:
        raise ValueError("refusing unpinned, non-development or protected input")
    rows, receipt=plan(map(json.loads,raw.splitlines()))
    if receipt["archive_development_scopes_seen"]!=rec["development_scopes_triaged"]:
        raise ValueError("development scope census changed")
    payload="".join(stable(r)+"\n" for r in rows).encode()
    (work/(LABEL+".jsonl.gz")).write_bytes(gzip.compress(payload,mtime=0))
    receipt.update(source_triage_sha256=rec["output_sha256"],private_graph_sha256=sha256(payload).hexdigest())
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True))
    for batch in rows[:8]:
        print(stable((batch["historical_lookup"],len(batch["conditional_whole_groups"]),[(r["language"],r["word"]) for r in batch["eligible_recipients"]])))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
