"""Reassemble all accessible adopted evidence in a separate, read-only-compatible index."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
import unicodedata as U
from zipfile import ZipFile
from intake_stage642 import canonical

LANGS=("de","en","es","fr","it","ru")
ARCHIVES={
 "exact":("Interal_6.4.1_exact_and_derivative_routes.zip","bba3216fdc3a8d28b950b8787942c4fc214185a579b957cd493e95a412311bcc"),
 "raw":("Interal_6.4.1_full_source_replay.zip","e0455a057c256d43e8bf0ba8eaff4699ba783500123a4a31c93821e54bb815af"),
 "redo":("Interal_6.4.1_redo567_verified.zip","b5dab0b34de2816515d6519df1955889d21707c9f2fda8b3e03ae0510e20befc"),
}

# Verified supplements to 6.4.1's two exact editorial annotations. This is a
# finite title-and-ID map, not a parenthesis-stripping normalization rule.
EDITORIAL = {
 "10184":("salve (приветствие)","salve"),"10545":("subsequent (геол.)","subsequent"),
 "10765":("sole (единственный)","sole"),"10927":("sonar (издавать звук)","sonar"),
 "1115":("faction (группировка)","faction"),"11711":("temporal (относящийся ко времени)","temporal"),
 "12425":("very (исторически)","very"),"12665":("vocal (голосовой)","vocal"),
 "3251":("current (течение; текущий)","current"),"3402":("date (дата)","date"),
 "3427":("date (дата)","date"),"3435":("don (дар)","don"),"3439":("data (дата документа)","data"),
 "3544":("dentin (брит. dentine)","dentin"),"3582":("дантист (истор. дентист)","дантист"),
 "3937":("erratum (мн. errata)","erratum"),"4601":("found (основывать)","found"),
 "4602":("founder (основатель)","founder"),"5309":("heredero (ж. heredera)","heredero"),
 "716":("auditore (устар.)","auditore"),"8319":("nombre (число)","nombre"),
 "910":("mort (охотничий сигнал о гибели животного)","mort"),
 "9585":("ripugnante (вариант repugnante)","ripugnante"),
}

SCHEMA="""
CREATE TABLE archive_evidence(id TEXT PRIMARY KEY, family_label TEXT, language TEXT, word TEXT, pos TEXT,
 archive_status TEXT, archive_line INTEGER, document_json TEXT NOT NULL);
CREATE TABLE original_owner_decision(id TEXT PRIMARY KEY, exact_family TEXT, language TEXT, word TEXT,
 lexeme TEXT NOT NULL, sense TEXT NOT NULL, status TEXT, source_json TEXT NOT NULL,
 UNIQUE(exact_family,language,lexeme,sense));
CREATE TABLE scoped_batch_outcome(id TEXT PRIMARY KEY, exact_family TEXT, language TEXT, word TEXT,
 lexeme TEXT NOT NULL, sense TEXT NOT NULL, evidence_status TEXT, frequency_state TEXT, source_json TEXT NOT NULL);
CREATE TABLE new_native_reading(exact_family TEXT,language TEXT,word TEXT,archive_sha TEXT,line INTEGER,slot INTEGER,
 source_json TEXT NOT NULL, PRIMARY KEY(exact_family,language,archive_sha,line,slot)) WITHOUT ROWID;
CREATE TABLE added_search_pair(query TEXT,language TEXT,word TEXT, PRIMARY KEY(query,language,word)) WITHOUT ROWID;
CREATE TABLE search_evidence(query TEXT,language TEXT,word TEXT,layer TEXT, source_locator TEXT,
 witness_sha TEXT, payload TEXT NOT NULL,
 PRIMARY KEY(query,language,word,layer,witness_sha),
 FOREIGN KEY(query,language,word) REFERENCES added_search_pair(query,language,word)) WITHOUT ROWID;
CREATE TABLE english_affix_reading(exact_family TEXT,language TEXT,word TEXT,archive_sha TEXT,line INTEGER,slot INTEGER,
 status TEXT NOT NULL,source_json TEXT NOT NULL,PRIMARY KEY(exact_family,language,archive_sha,line,slot)) WITHOUT ROWID;
CREATE TABLE extended_article_reading(exact_family TEXT,language TEXT,word TEXT,archive_sha TEXT,line INTEGER,slot INTEGER,
 status TEXT NOT NULL,frequency_state TEXT NOT NULL,source_json TEXT NOT NULL,
 PRIMARY KEY(exact_family,language,word,archive_sha,line,slot)) WITHOUT ROWID;
CREATE TABLE archived_boundary_evidence(id TEXT PRIMARY KEY, target_family TEXT, language TEXT, word TEXT,
 lexeme TEXT NOT NULL, sense TEXT NOT NULL, status TEXT, source_json TEXT NOT NULL);
CREATE TABLE archive_boundary_addendum(id TEXT PRIMARY KEY REFERENCES archived_boundary_evidence(id),
 status TEXT NOT NULL,source_json TEXT NOT NULL);
CREATE TABLE owner_boundary_resolution(id TEXT PRIMARY KEY REFERENCES archived_boundary_evidence(id),
 verdict TEXT NOT NULL, reason_code TEXT, reply_sha256 TEXT NOT NULL, source_json TEXT NOT NULL);
CREATE TABLE input_source(name TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE development_archive_crosswalk(archive_id TEXT REFERENCES archive_evidence(id), development_id TEXT PRIMARY KEY,
 family TEXT,language TEXT,word TEXT,lexeme TEXT,sense TEXT, linkage TEXT, note TEXT);
CREATE TABLE imported_case_654(id TEXT PRIMARY KEY, priority TEXT, source_json TEXT NOT NULL);
CREATE TABLE annotation_assertion(id TEXT PRIMARY KEY, exact_family TEXT,language TEXT,word TEXT,
 lexeme TEXT,sense TEXT, disposition TEXT, source_json TEXT NOT NULL);
CREATE TABLE previous_catalog_history(id TEXT PRIMARY KEY, exact_family TEXT,language TEXT,word TEXT,
 eligibility TEXT, authority TEXT, working_status INTEGER, source_json TEXT NOT NULL);
CREATE TABLE source_article_slot(exact_family TEXT,language TEXT,word TEXT,archive_sha TEXT,line INTEGER,slot INTEGER,
 status TEXT NOT NULL, source_json TEXT NOT NULL,PRIMARY KEY(exact_family,language,archive_sha,line,slot)) WITHOUT ROWID;
CREATE TABLE archive_case_provenance(control TEXT PRIMARY KEY,count INTEGER NOT NULL);
"""

def pinned_rows(path,receipt,k):
    b=gzip.decompress(path.read_bytes())
    if sha256(b).hexdigest()!=receipt[k]:raise ValueError(f"{path.name} checksum mismatch")
    return list(map(json.loads,b.splitlines()))

def build(work, diag, inputs, lib, out):
    sys.path.insert(0,str(diag))
    from retrieval import open_snapshot, check_pin, proposal_present
    from reconcile_archives import stage02_records, match_fields
    docs, source_tsv=stage02_records(lib/"Interal_180_etap02_final подправлено.docx")
    if len(docs)!=12890 or len({o["family"] for o,_ in docs.values()})!=180:raise ValueError("archive census mismatch")
    p=out.with_suffix(".partial")
    if p.exists():p.unlink()
    d=sqlite3.connect(p)
    d.execute("pragma foreign_keys=on")
    d.executescript(SCHEMA)
    for k,(row,n) in sorted(docs.items()):
        if row["language"] not in LANGS or (row["current_status"]=="confirmed" and not all(row[s] for s in ("sense","formal_chain","sources"))):
            raise ValueError(f"{k}: malformed source record")
        d.execute("INSERT INTO archive_evidence VALUES (?,?,?,?,?,?,?,?)",(k,row["family"],row["language"],row["word"],row["pos"],row["current_status"],n,canonical(row)))
    stageout=work/"first-batch-evidence-receipt.json"
    first=pinned_rows(work/"first-batch-evidence-45.jsonl.gz",json.loads(stageout.read_text()),"output_uncompressed_sha256")
    batch=pinned_rows(work/"prior-authority-and-review-654.jsonl.gz",json.loads((work/"partition-receipt.json").read_text()),"sha256")
    authority=pinned_rows(work/"intake"/"scoped-owner-decisions.jsonl.gz",json.loads((work/"intake"/"intake-receipt.json").read_text()),"authority_inventory_sha256")
    native_ok=pinned_rows(work/"native-confirmed-branch-readings.jsonl.gz",json.loads((work/"native-confirmed-branch-receipt.json").read_text()),"output_uncompressed_sha256")
    more_native=work/"native-extra-es-readings.jsonl.gz"
    if more_native.exists():
        native_ok.extend(pinned_rows(more_native,json.loads((work/"native-extra-es-receipt.json").read_text()),"output_uncompressed_sha256"))
    native_open=pinned_rows(work/"native-open-readings-220.jsonl.gz",json.loads((work/"native-open-readings-receipt.json").read_text()),"output_uncompressed_sha256")
    native_p=pinned_rows(work/"productive-native-proposals-1322.jsonl.gz",json.loads((work/"productive-native-proposals-receipt.json").read_text()),"uncompressed_sha256")
    families={r["family"] for r in native_ok}
    approved_slots=set()
    for r in native_ok:
        x=r["source_reading"];key=(r["family"],r["language"],x["archive_sha256"],x["line"],x["slot"])
        if key in approved_slots:raise ValueError("more than one decision for exact reading")
        approved_slots.add(key)
        d.execute("INSERT INTO new_native_reading VALUES (?,?,?,?,?,?,?)",(*key[:2],r["word"],*key[2:],canonical(r)))
    corekeys=set()
    for r in native_open:
        family=r["query"].replace(":element:",":family:",1)
        for a in r["reading_options"]:
            for slot in a["senses"]:
                k=(family,r["language"],a["archive_sha256"],a["line"],slot["slot"])
                if k in corekeys:continue
                corekeys.add(k)
                d.execute("INSERT INTO source_article_slot VALUES (?,?,?,?,?,?,?,?)",
                          (*k[:2],r["word"],*k[2:],"evidence_confirmed" if k in approved_slots else "requires_review",
                           canonical({"pos":a["pos"],"raw_sha256":a["raw_sha256"],**slot})))
    if not approved_slots<=corekeys:raise ValueError("unscoped new evidence")
    boundary_receipt=work/"finite-archive-boundary-decisions-receipt.json"
    if boundary_receipt.exists():
        boundary=json.loads(boundary_receipt.read_text())
        controls=pinned_rows(work/"exact-methodology-exclusion-controls.jsonl.gz",boundary,"exact_methodology_controls_sha256")
        for r in controls:
            loc=r["locator"]
            key=(r["family"],r["language"],loc["archive_sha256"],loc["line"],loc["slot"])
            if key not in corekeys or key in approved_slots:raise ValueError("methodology exclusion lost scope or conflicts")
            cursor=d.execute("""UPDATE source_article_slot SET status=?,source_json=?
                               WHERE exact_family=? AND language=? AND archive_sha=? AND line=? AND slot=? AND word=?""",
                             (r["status"],canonical(r),*key,r["word"]))
            if cursor.rowcount!=1:raise ValueError("exact excluded article scope missing")

    native_remaining=work/"remaining-native-batch-decisions-240.jsonl.gz"
    if native_remaining.exists():
        pin=json.loads((work/"remaining-native-batch-decisions-receipt.json").read_text())
        for r in pinned_rows(native_remaining,pin,"output_uncompressed_sha256"):
            loc=r["source"]
            if r["published_membership_changed"] or r["stable_registry_id_assigned"]:
                raise ValueError("native documentary evidence cannot grant normative scope")
            cursor=d.execute("""UPDATE source_article_slot SET status=?,source_json=? WHERE exact_family=? AND language=?
                                AND word=? AND archive_sha=? AND line=? AND slot=? AND status='requires_review'""",
                             (r["disposition"],canonical(r),r["family"],r["language"],r["word"],loc["archive_sha256"],loc["line"],loc["slot"]))
            if cursor.rowcount!=1:raise ValueError("native review transferred away from former exact pending slot")

    english=work/"english-affix-reading-decisions.jsonl.gz"
    if english.exists():
        for r in pinned_rows(english,json.loads((work/"english-affix-reading-decisions-receipt.json").read_text()),"uncompressed_sha256"):
            loc=r["source_reading"]
            f=r["query"].replace(":element:",":family:",1)
            if r["language"]!="en" or r["published_membership_changed"] or r["stable_registry_id_assigned"]:raise ValueError("Invalid English overlay")
            d.execute("INSERT INTO english_affix_reading VALUES (?,?,?,?,?,?,?,?)",(f,"en",r["word"],loc["archive_sha256"],loc["line"],loc["slot"],r["evidence_status"],canonical(r)))
    current=work/"reviewed-current-forms-59.jsonl.gz"
    if current.exists():
        p_current=json.loads((work/"reviewed-current-forms-receipt.json").read_text())
        for r in pinned_rows(current,p_current,"output_uncompressed_sha256"):
            loc=r["source_reading"]
            if r["official_scope_id_assigned"] or r["published_membership_changed"] or r["model_assigned"]:
                raise ValueError("experimental compound review cannot grant authority")
            d.execute("INSERT INTO extended_article_reading VALUES (?,?,?,?,?,?,?,?,?)",
                      (r["family"],r["language"],r["word"],loc["archive_sha256"],loc["line"],loc["slot"],
                       r["evidence_status"],r["frequency_state"],canonical(r)))
    full_loans=work/"documented-full-loans-4.jsonl.gz"
    if full_loans.exists():
        p_loans=json.loads((work/"classical-reading-review-receipt.json").read_text())
        for r in pinned_rows(full_loans,p_loans,"full_loan_scope_sha256"):
            loc=r["modern_source_scope"]
            if r["published_membership_changed"]:raise ValueError("loan attestation cannot grant authority")
            f=r["query"].replace(":element:",":family:",1) if r["query"].startswith("et11:element:") else r["query"]
            for slot in loc["lexical_slots"]:
                d.execute("INSERT INTO extended_article_reading VALUES (?,?,?,?,?,?,?,?,?)",
                          (f,r["language"],r["word"],loc["archive_sha256"],loc["line"],slot,r["status"],"not_evaluated",canonical(r)))
    glemm_finite=work/"finite-glemm-reading-decisions-19.jsonl.gz"
    if glemm_finite.exists():
        p_glemm=json.loads((work/"finite-glemm-reading-decisions-receipt.json").read_text())
        for r in pinned_rows(glemm_finite,p_glemm,"sha256"):
            loc=r["source_reading"]
            if r["official_scope_id_assigned"] or r["published_membership_changed"]:
                raise ValueError("morphologic research cannot grant authority")
            d.execute("INSERT INTO extended_article_reading VALUES (?,?,?,?,?,?,?,?,?)",
                      (r["family"],r["language"],r["word"],loc["archive_sha256"],loc["line"],loc["slot"],
                       r["evidence_status"],"not_evaluated",canonical(r)))
    nested=work/"nested-terminal-boundary-results.jsonl.gz"
    if nested.exists():
        p_nested=json.loads((work/"nested-terminal-boundary-receipt.json").read_text())
        for r in pinned_rows(nested,p_nested,"sha256"):
            loc=r["source_reading"]
            if r["published_membership_changed"]:raise ValueError("nested etymology cannot grant authority")
            d.execute("INSERT INTO extended_article_reading VALUES (?,?,?,?,?,?,?,?,?)",
                      (r["family"],r["language"],r["word"],loc["archive_sha256"],loc["line"],loc["slot"],
                       r["evidence_status"],"not_evaluated",canonical(r)))
    source_gaps=work/"finite-source-gap-decisions-34.jsonl.gz"
    if source_gaps.exists():
        p_gap=json.loads((work/"finite-source-gap-decisions-receipt.json").read_text())
        for r in pinned_rows(source_gaps,p_gap,"sha256"):
            if r["canonical_membership_changed"]:raise ValueError("gap research cannot grant authority")
            for loc in r["exact_verified_slots"]:
                if r["status"]!="documented_exact_reading_do_not_generalize":raise ValueError("unresolved gap assigned an admitted slot")
                d.execute("INSERT INTO extended_article_reading VALUES (?,?,?,?,?,?,?,?,?)",
                          (r["family"],r["language"],r["word"],loc["archive_sha256"],loc["line"],loc["slot"],
                           "confirmed_documentary_current_correspondence","not_evaluated",canonical(r)))
    d.executemany("INSERT INTO scoped_batch_outcome VALUES (?,?,?,?,?,?,?,?,?)",
       ((r["id"],r["family"],r["language"],r["word"],r["lexeme_id"],r["sense_id"],r["evidence_status"],r["frequency_state"],canonical(r)) for r in first))
    d.executemany("INSERT INTO imported_case_654 VALUES (?,?,?)",((r["id"],r["priority"],canonical(r)) for r in batch))
    for r in authority:
        values=(r["id"],r["family"],r["language"],r["word"],r["lexeme_id"],r["sense_id"])
        if r.get("entry_id"):
            d.execute("INSERT INTO original_owner_decision VALUES (?,?,?,?,?,?,?,?)",(*values,r["status"],canonical(r)))
        else:
            d.execute("INSERT INTO annotation_assertion VALUES (?,?,?,?,?,?,?,?)",(*values,r.get("outcome",r.get("status")),canonical(r)))
    dataset={}
    lane_totals=Counter()
    def ingest(lane,rows):
        for r,location in rows:
            key=(r.get("query"),r.get("language"),U.normalize("NFC",r.get("word") or ""))
            if not all(key) or key[1] not in LANGS or r.get("status","candidate_only")!="candidate_only":
                raise ValueError(f"unrecognized {lane} witness at {location}")
            e=canonical(r);h=sha256(e.encode()).hexdigest()
            d.execute("INSERT OR IGNORE INTO added_search_pair VALUES (?,?,?)",key)
            c=d.execute("INSERT OR IGNORE INTO search_evidence VALUES (?,?,?,?,?,?,?)",(*key,lane,location,h,e))
            lane_totals[lane]+=c.rowcount
    def from_gz(path):
        with gzip.open(path,"rb") as f:
            yield from ((json.loads(b),f"{path.name}:{i}") for i,b in enumerate(f,1))
    def from_zip(z,name,compression=False):
        with z.open(name) as f:
            stream=gzip.GzipFile(fileobj=f) if compression else f
            yield from ((json.loads(b),f"{name}:{i}") for i,b in enumerate(stream,1))
    for name,(f,h) in ARCHIVES.items():
        check_pin(lib/f,h);dataset[f]=h
        with ZipFile(lib/f) as z:
            if name=="exact":
                for l in LANGS:ingest("anchored_wiktionary",from_zip(z,f"wiktionary/{l}-routes.jsonl"))
                ingest("anchored_glemm_definitions",from_zip(z,"glemm/definition-candidates.jsonl"))
            elif name=="raw":ingest("all_native_source_replay",from_zip(z,"result/route-candidates.jsonl"))
            elif name=="redo":ingest("redo567_article_local",from_zip(z,"final/candidate-routes.jsonl"))
    lock=(
       ("native-candidates.jsonl.gz","505290aceadc7a25d76b866cf871f1d04aac7657704e1c93f724077326fde2c3"),
       ("closure641/closure641.zip","4cd4e1229eb0505b101418b72ac34342fbfb840ea15b5db00a12e960cb51b567"),
       ("closure641/guard641.zip","1bcf5b02b997f2b202a53c059212c8b35b169ccf37b1a92785ee3f4d3d2f1d17"))
    for name,h in lock:check_pin(diag/name,h);dataset[name]=h
    ingest("native_graph",from_gz(diag/"native-candidates.jsonl.gz"))
    editions=json.loads((diag/"edition-ledger"/"receipt.json").read_text())["languages"]
    for l in LANGS:
        f=diag/"edition-candidates"/f"{l}.jsonl.gz";check_pin(f,editions[l]["candidates_sha256"])
        dataset[f"edition-candidates/{f.name}"]=editions[l]["candidates_sha256"]
        ingest("full_english_edition",from_gz(f))
    with ZipFile(diag/"closure641"/"closure641.zip") as z:
        ingest("supplementary_routes",from_zip(z,"consolidated/candidate-routes.jsonl"))
    with ZipFile(diag/"closure641"/"guard641.zip") as z:
        ingest("root_guarded",from_zip(z,"guard1/root_bound_pos_typed.jsonl.gz",True))
    for r in native_p:
        ingest("native_prose_proposals",((x,f"productive-native:{x['language']}:{x['line']}") for x in r["candidate_routes"]))
    with open_snapshot(inputs) as src:
        aliases={q:(json.loads(a) if a else []) for q,a in src.execute("SELECT id,json_extract(payload,'$.previous_labels') FROM query_metadata")}
        if boundary_receipt.exists():
            names={}
            for q,labels in aliases.items():
                for label in labels:
                    names.setdefault(label,set()).add(q)
            for r in pinned_rows(work/"finite-archive-boundary-decisions.jsonl.gz",boundary,"output_uncompressed_sha256"):
                (q,)=names[r["archive_label"]]
                if r["reattached_to_working_register"] or r["production_changed"]:raise ValueError("Unexpected boundary authority")
                d.execute("INSERT INTO archived_boundary_evidence VALUES (?,?,?,?,?,?,?,?)",(r["id"],q.replace(":element:",":family:",1),r["language"],r["word"],
                 r["lexeme_id"],r["sense_id"],r["documentary_result"],canonical(r)))
        for i,f,l,w,u,s,payload in src.execute("""SELECT id,family,language,word,lexeme_id,sense_id,payload FROM archival_diagnostic
              WHERE split='development' ORDER BY id"""):
            x=json.loads(payload); locator=x.get("locator") or {}; aid=locator.get("source_record_id")
            if aid not in docs:continue
            row,n=docs[aid]; lab=f or x.get("family_label_id")
            if not lab:continue
            q=lab.replace(":family:",":element:",1)
            errors,_=match_fields({"family":lab,"language":l,"word":w,"pos":row["pos"],"gloss":x.get("gloss")},row,aid,aliases.get(q,[]),allow_editorial=True)
            # Archive negatives are preserved rather than rewritten by the positive matcher.
            exclude_only=errors==["prior_confirmed"] and row["current_status"]=="excluded"
            editorial_note=errors==["word"] and EDITORIAL.get(aid)==(row["word"],w)
            archive_label_only=(f is None and lab=="et11:archive-family:"+row["family"] and
                x.get("effective_state")=="role_unresolved" and set(errors)<={"family","prior_confirmed"})
            if editorial_note:
                state="exact_archival_scope_with_editorial_note"
            elif not errors or exclude_only:
                state="exact_archival_scope"
            elif archive_label_only:
                state="source_bound_live_family_unassigned"
            else:
                state="not_silently_matched"
            d.execute("INSERT INTO development_archive_crosswalk VALUES (?,?,?,?,?,?,?,?,?)",(aid,i,f,l,w,u,s,state,canonical(errors)))
        for i,f,l,w,el,au,wm,doc in src.execute("SELECT id,family,language,lemma,eligibility,authority,working_membership,payload FROM catalog_decision ORDER BY id"):
            d.execute("INSERT INTO previous_catalog_history VALUES (?,?,?,?,?,?,?,?)",(i,f,l,w,el,au,wm,doc))
        counts=Counter()
        for q,l,w in d.execute("SELECT query,language,word FROM added_search_pair ORDER BY query,language,word"):
            counts[l,"reuses_baseline_pair" if proposal_present(src,(q,l,w)) else "additional_to_four_baseline_layers"]+=1
    addendum=work/"archive-boundary-addendum-9.jsonl.gz"
    if addendum.exists():
        p_archive=json.loads((work/"archive-boundary-addendum-receipt.json").read_text())
        for r in pinned_rows(addendum,p_archive,"sha256"):
            got=d.execute("SELECT language,word,lexeme,sense,status FROM archived_boundary_evidence WHERE id=?",(r["archive_member"],)).fetchone()
            if got!=(r["language"],r["word"],r["lexeme_id"],r["sense_id"],"insufficient_exact_non_deformation_evidence"):
                raise ValueError("addendum must cite existing exact archived boundary research")
            if r["authoritative_resolution_changed"] or r["effective_membership_changed"]:
                raise ValueError("addendum cannot grant a normative decision")
            d.execute("INSERT INTO archive_boundary_addendum VALUES (?,?,?)",(r["archive_member"],r["documentary_result"],canonical(r)))
    owner_boundary=work/"owner-boundary-response-642.jsonl.gz"
    owner_resolution_receipt=None
    if owner_boundary.exists():
        owner_resolution_receipt=json.loads((work/"owner-boundary-response-642-receipt.json").read_text())
        for r in pinned_rows(owner_boundary,owner_resolution_receipt,"uncompressed_sha256"):
            k=(r["archive_member_id"],r["family"],r["language"],r["word"],r["lexeme_id"],r["sense_id"])
            source=d.execute("""SELECT a.status FROM archive_boundary_addendum a JOIN archived_boundary_evidence b ON a.id=b.id
                           WHERE a.id=? AND b.target_family=? AND b.language=? AND b.word=? AND b.lexeme=? AND b.sense=?""",k).fetchall()
            if source!=[("unresolved_national_boundary",)] or r["production_release_allowed"] or r["published_membership_changed"]:
                raise ValueError("owner decision must not alter the earlier scope")
            if d.execute("""SELECT 1 FROM original_owner_decision WHERE exact_family=? AND language=? AND word=? AND lexeme=? AND sense=?""",k[1:]).fetchone():
                raise ValueError("new authority would conflict with an earlier exact decision")
            d.execute("INSERT INTO owner_boundary_resolution VALUES (?,?,?,?,?)",
                (k[0],r["experimental_membership_research_status"],r["owner_reason_code"],r["provenance_sha256"],canonical(r)))
    d.executemany("INSERT INTO input_source VALUES (?,?)",sorted(dataset.items()))
    logic_counts={"archive":dict(d.execute("SELECT archive_status,count(*) FROM archive_evidence GROUP BY archive_status")),
            "archive_crosswalk":dict(d.execute("SELECT linkage,count(*) FROM development_archive_crosswalk GROUP BY linkage")),
            "owner":dict(d.execute("SELECT status,count(*) FROM original_owner_decision GROUP BY status")),
            "reading_slots":dict(d.execute("SELECT status,count(*) FROM source_article_slot GROUP BY status")),
            "english_affix_slots":dict(d.execute("SELECT status,count(*) FROM english_affix_reading GROUP BY status")),
            "extended_article_reading":dict(d.execute("SELECT status,count(*) FROM extended_article_reading GROUP BY status")),
            "owner_boundary_resolution":dict(d.execute("SELECT verdict,count(*) FROM owner_boundary_resolution GROUP BY verdict")),
            "archival_addendum":dict(d.execute("SELECT status,count(*) FROM archive_boundary_addendum GROUP BY status")),
            "archival_boundary":dict(d.execute("SELECT status,count(*) FROM archived_boundary_evidence GROUP BY status"))}
    if d.execute("pragma integrity_check").fetchone()!=("ok",) or d.execute("pragma foreign_key_check").fetchone() is not None:
        raise ValueError("integrity failure")
    d.commit();d.close();p.replace(out)
    receipt={"status":"experimental_owner_boundary_review_recorded" if owner_resolution_receipt and not owner_resolution_receipt["remaining_exact_readings"] else "experimental_evidence_integrated_stage_open","archive_approved_table_sha256":source_tsv,
       "languages":LANGS,"source_layers":dict(lane_totals),"source_archive_counts":logic_counts,
       "distinct_additional_layer_pairs":sum(counts.values()),"candidate_pair_counts":[[l,k,n] for (l,k),n in sorted(counts.items())],
       "published_memberships_changed":0,"closed_test_used":False,"production_changed":False,
       "notes":"Extra pairs and witnesses are search records, not newly approved memberships. Original four large tables stay immutable and are at the paths used to build this overlay."}
    out.with_suffix(".json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","diagnostic","inputs","library","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    build(a.work,a.diagnostic,a.inputs,a.library,a.out)
