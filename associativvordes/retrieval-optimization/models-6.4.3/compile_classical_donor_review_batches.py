"""Group archival source leads for review, never for model or frequency assignment."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import unicodedata

from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import MEMBER_LOCK, digest, dump, sql

TAG=re.compile(r"(?:\blat(?:in(?:um|o)?)?\.|\blate Latin\s+|\bлат\.)\s*([a-zA-ZÀ-ſ][a-zA-ZÀ-ſ-]{3,})",re.I)
LABEL="stage643-classical-donor-review-batches"

def hints(chain):
    # This is lookup-only. Hyphenated and normalized forms never prove identity.
    for title in TAG.findall(chain):
        w=unicodedata.normalize("NFKD",title).encode("ascii","ignore").decode().casefold()
        if w.isalpha():yield w

def compile_batches(work,member):
    if digest(member)!=MEMBER_LOCK: raise ValueError("archive source pin changed")
    n="stage643-exclusive-outstanding-evidence"
    groups={g["old_model"]:g for g in locked(work,n+".jsonl.gz",n+"-receipt.json","output_sha256")}
    n2="integrated-model-scope-evidence"
    scopes={r["scope"]:r for r in locked(work,n2+".jsonl.gz",n2+"-receipt.json","scope_sha256")}
    pending={}
    for g in groups.values():
        if g["first_actual_blocker"]!="earliest_model_documentation_needed":continue
        for scope in g["scopes_awaiting_current_formative_proof"]:
            if scope in pending:raise ValueError("ambiguous pending archival scope")
            pending[scope]=g
    clusters=defaultdict(list); observed=Counter()
    with sql(member) as conn:
        for i,pos,raw in conn.execute("SELECT id,pos,document_json FROM archive_evidence WHERE archive_status='confirmed'"):
            scope="et11:membership:"+i
            if scope not in pending:continue
            g,s=pending[scope],scopes[scope]
            if s["language"]!=g["language"] or s["family"]!=g["family"] or s["documented_model"]:
                raise ValueError("pending-source review scope no longer matches the durable ledger")
            if s["authority"] not in {"exact_confirmed_archive_scope","owner_accepted","prior_owner_working_scope"} or s["role"]=="base" or s.get("owner_derivative_rank_exclusion"):
                observed["excluded_by_role_or_authority"]+=1;continue
            obj=json.loads(raw)
            for head in sorted(set(hints(obj.get("formal_chain") or ""))):
                clusters[g["family"],head].append(dict(scope=scope,word=s["word"],language=s["language"],archive_pos=pos,old_model=g["old_model"]))
    batches=[]
    for (family,head),slots in clusters.items():
        ids=defaultdict(set);languages=Counter()
        for row in slots: ids[row["old_model"]].add(row["scope"]); languages[row["language"]]+=1
        finish=sorted(k for k,ss in ids.items() if ss==set(groups[k]["scopes_awaiting_current_formative_proof"]))
        batches.append(dict(family=family,headline_lookup_hint=head,scopes=sorted(slots,key=lambda x:(x["language"],x["scope"])),
            by_language=dict(languages),groups_with_all_missing_slots_in_this_batch=finish,
            direct_publisher_reading_still_required=True,approved_membership_changes=0,established_formations=0,established_frequencies=0))
    batches.sort(key=lambda r:(-len(r["groups_with_all_missing_slots_in_this_batch"]),-len(r["by_language"]),-len(r["scopes"]),r["family"],r["headline_lookup_hint"]))
    receipt=dict(source_blocker_file=json.loads((work/(n+"-receipt.json")).read_text())["output_sha256"],
        archival_overlay_sha256=MEMBER_LOCK,earliest_formation_pending_exact_scopes=len(pending),
        available_candidate_clusters=len(batches),distinct_candidate_scopes=len({r["scope"] for b in batches for r in b["scopes"]}),
        clusters_covering_multiple_pending_group_blockers=sum(len(b["groups_with_all_missing_slots_in_this_batch"])>=2 for b in batches),
        proposal_only=True,no_sources_promoted_from_archive_hints=True,production_changed=False,output_sha256=dump(work/(LABEL+".jsonl.gz"),batches))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--member",type=Path,required=True)
    a=p.parse_args()
    compile_batches(a.work,a.member)
