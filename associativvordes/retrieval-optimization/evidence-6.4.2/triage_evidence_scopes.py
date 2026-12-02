"""Reconcile new candidate keys against prior authority and rank still-open evidence work."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sqlite3
import sys
import unicodedata as U
from intake_stage642 import dump

def documented_status(layer,p):
    if layer in ("anchored_glemm_definitions","supplementary_routes"):
        if layer=="anchored_glemm_definitions" and p.get("direction_proven") is not True:
            return "morphology_no_direction"
        return "supplementary_needs_scope"
    source=p.get("source") or p.get("witness") or {}
    pos=(source.get("pos") if isinstance(source,dict) else None)
    if layer=="anchored_wiktionary":
        seed=p.get("seed",{})
        if not (seed.get("lexeme_id") and seed.get("sense_id") and seed.get("approved_table_line") and pos):
            return "source_needs_scope_and_anchor"
        if pos in {"name","proper-noun","symbol","phrase","character"}:return "onomastic_or_nonordinary_pos_pending"
        if source.get("glosses") and source.get("raw_sha256") and (p.get("base") or p.get("relation")):
            return "exact_article_and_known_seed_boundary_pending"
    elif layer in ("native_prose_proposals","all_native_source_replay","redo567_article_local","root_guarded"):
        if layer=="native_prose_proposals":
            if p.get("pos") in {"name","proper-noun","symbol","phrase","character"}:
                return "onomastic_or_nonordinary_pos_pending"
            if p.get("raw_sha256") and p.get("line"):return "exact_article_needs_sense_and_boundary"
        elif layer=="all_native_source_replay" and pos and source.get("glosses"):
            return "exact_article_needs_sense_and_boundary"
        return "source_needs_scope_and_anchor"
    return "graph_only_until_article_binding"

RANK=("exact_article_and_known_seed_boundary_pending","exact_article_needs_sense_and_boundary",
      "source_needs_scope_and_anchor","supplementary_needs_scope","morphology_no_direction",
      "graph_only_until_article_binding","onomastic_or_nonordinary_pos_pending")

def canonical_title(w):
    return U.normalize("NFC",w)

def audit(snapshot,db,out):
    pos=defaultdict(set); negate=defaultdict(set)
    for i,f,l,w,s in db.execute("""SELECT x.development_id,x.family,x.language,x.word,a.archive_status
        FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
        WHERE x.family IS NOT NULL AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')"""):
        q=f.replace(":family:",":element:",1)
        (pos if s=="confirmed" else negate)[q,l,canonical_title(w)].add(i)
    for i,f,l,w,s in db.execute("SELECT id,exact_family,language,word,status FROM original_owner_decision"):
        q=f.replace(":family:",":element:",1)
        (pos if s=="eligible" else negate)[q,l,canonical_title(w)].add(i)
    for i,f,l,w,s in db.execute("SELECT id,exact_family,language,word,disposition FROM annotation_assertion WHERE disposition='owner_rejected'"):
        negate[f.replace(":family:",":element:",1),l,canonical_title(w)].add(i)
    exact_review=defaultdict(list)
    for f,l,w,archive,line,slot in db.execute("SELECT exact_family,language,word,archive_sha,line,slot FROM new_native_reading"):
        exact_review[f.replace(":family:",":element:",1),l,canonical_title(w)].append([archive,line,slot])
    rows=[];stats=Counter();classes=Counter();candidate_counts=Counter()
    for key,group in itertools.groupby(db.execute("""SELECT query,language,word,layer,witness_sha,payload
         FROM search_evidence ORDER BY query,language,word,layer,witness_sha"""),key=lambda row:row[:3]):
        q,l,w=key
        if any(snapshot.execute(f"SELECT 1 FROM {t} WHERE (query,language,word)=(?,?,?)",key).fetchone()
            for t in ("proposal","owner_proposal","chain.delta","glemm.delta")):
            candidate_counts[l,"baseline_reuse"]+=1
            continue
        candidate_counts[l,"additional_only"]+=1
        modes=defaultdict(list)
        for _,_,_,layer,sha,p in group:
            cls=documented_status(layer,json.loads(p))
            modes[cls].append([layer,sha])
        lane=next((x for x in RANK if x in modes),None)
        if lane is None:raise ValueError("unclassified source witness")
        if exact_review.get(key):review="confirmed_exact_source_reading_elsewhere"
        elif pos.get(key) or negate.get(key):review="existing_exact_scopes_preserved_no_spelling_transfer"
        else:review=lane
        reasons={
         "exact_article_and_known_seed_boundary_pending":"Exact article and an old sense-scoped seed exist; new sense and the retained national boundary are not bound yet.",
         "exact_article_needs_sense_and_boundary":"Article locator is present; its individual reading and national boundary need verification.",
         "source_needs_scope_and_anchor":"Need a uniquely read article and its documentary family anchor.",
         "supplementary_needs_scope":"Supplementary source does not establish exact member identity or the national boundary.",
         "morphology_no_direction":"The morphologic record does not prove a directed historical/derivational relation.",
         "graph_only_until_article_binding":"A graph path can be located but no admissible exact reading was bound.",
         "onomastic_or_nonordinary_pos_pending":"The recorded POS is onomastic or nonordinary; do not infer a lexical head without scope evidence.",
         "confirmed_exact_source_reading_elsewhere":"At least one precisely indexed dictionary reading is supported; other readings of this spelling are not transferred.",
         "existing_exact_scopes_preserved_no_spelling_transfer":"An existing decision is identified by its scope only; no new use of this spelling inherits it.",
        }
        stats[l,review]+=1;classes[review]+=1
        rows.append({"query":q,"language":l,"word":w,"study_disposition":review,
            "reason":reasons[review],"known_positive_ids":sorted(pos.get(key,())),
            "known_exclusion_ids":sorted(negate.get(key,())),"new_exact_dictionary_locators":exact_review.get(key,[]),
            "source_modes":dict(modes),"reading_membership_inferred_from_spelling":False})
    expected=sum(n for (l,k),n in candidate_counts.items() if k=="additional_only")
    if len(rows)!=expected or expected!=16971:raise ValueError("incomplete worklist")
    rec={"status":"evidence_triage_not_final_linguistic_dispositions","additional_pairs":len(rows),
         "by_language_and_study_disposition":[list(k)+[n] for k,n in sorted(stats.items())],
         "study_dispositions":dict(classes),"output_uncompressed_sha256":dump(out/"additional-evidence-triage.jsonl.gz",rows),
         "canonical_memberships_changed":0,"closed_test_used":False,"production_changed":False}
    (out/"additional-evidence-triage-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    return rec

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("inputs","diagnostic","evidence","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.diagnostic))
    from retrieval import open_snapshot
    with open_snapshot(a.inputs) as s, sqlite3.connect(a.evidence.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        print(json.dumps(audit(s,db,a.out),sort_keys=True))
