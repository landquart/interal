"""Compile documented Stage 6.4.1 scope judgments against an immutable snapshot."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from exact_archive import scope
from owner_correspondence import bind_owner_pagn,load_owner_pagn
from retrieval import check_pin,digest,open_snapshot

HERE=Path(__file__).parent
PREVIOUS="2f961d24656f3f09773e1e3cd1648ffcfe91ceb3c3aa017e1e631acde2166e01"
PUBLISHED_REVIEW_PIN="73ed6fb55bd4b5d5b45d6b09fc111e84a83de0a289b2d929d956964792d7460e"
STATUSES={"documentary_supported_exact_spelling_ipm","documentary_supported_frequency_hold",
          "variant_or_form_no_separate_model","exact_reading_open"}
CONFIRMED_COUNTS={"documentary_supported_exact_spelling_ipm":36,"documentary_supported_frequency_hold":3,
                  "variant_or_form_no_separate_model":3,"exact_reading_open":3}

def positive_freq(db,lang,word):
    records=db.execute("SELECT payload FROM spelling_frequency WHERE language=? AND word=? AND mode='exact'",(lang,word)).fetchall()
    if len(records)>1:raise ValueError("Nonunique spelling profile")
    if not records:return []
    data=json.loads(records[0][0])
    return [{"source":a["source"],"ipm":v["ipm"],"rank":v.get("rank")} for a in data["observations"] for v in a["hits"]
            if v.get("match")=="exact" and v.get("spelling")==word and v.get("ipm",0)>0]

def compile_review(inputs,previous,out):
    check_pin(previous,PREVIOUS)
    data=list(map(json.loads,previous.open(encoding="utf-8")))
    edits=HERE/"provisional-evidence-judgments.tsv"
    with edits.open(encoding="utf-8") as f:
        judges={x["id"]:x for x in csv.DictReader(f,delimiter="\t")}
    result=[];used=set()
    with open_snapshot(inputs) as db:
        owner=bind_owner_pagn(db,load_owner_pagn(HERE/"owner-pagn-decisions.json"))
        for r in data:
            i=r["id"].rsplit(":",1)[-1]; q=r["family"].replace(":family:",":element:",1)
            raw={**r,"query":q}; k=scope(raw)
            row=db.execute("""SELECT family, language, word, lexeme_id, sense_id, split, payload FROM archival_diagnostic
              WHERE id=?""",(r["id"],)).fetchone()
            if row is None or (*k[1:],"development")!=row[:6] or json.loads(row[6])["gloss"]!=r["requested_gloss"]:
                raise ValueError(f"{r['id']}: archive scope does not match")
            if k in owner:
                if i in judges:raise ValueError("Owner resolution entered twice")
                o=owner[k];note="The documented companio branch is etymologically related; owner confirmed pagn for this exact reading."
                corr=o["national_form"];links=o["source_links"];provenance=o["decision_id"];decision="supported"
            else:
                h=judges[i];used.add(i);links=h["additional_source"].split(" | ");note=h["finding"]
                corr=h["correspondence"] or None;decision=h["decision"];provenance="documentary_review"
            positives=positive_freq(db,r["language"],r["word"])
            if decision=="supported":
                if not corr or not links or not note:raise ValueError("Unwitnessed positive judgment")
                status="documentary_supported_exact_spelling_ipm" if positives else "documentary_supported_frequency_hold"
            elif decision=="variant_or_form":
                status="variant_or_form_no_separate_model"
            elif decision=="open":
                status="exact_reading_open"
            else:raise ValueError("Undefined evidence status")
            result.append({"id":r["id"],**dict(zip(("query","family","language","word","lexeme_id","sense_id"),k)),
                "part_of_speech":r["word_pos"],"gloss":r["requested_gloss"],"classification":status,
                "supported_correspondence":corr if decision=="supported" else None,"finding":note,
                "provenance":provenance,"sources":links,"positive_exact_spelling_ipm":positives,
                "sense_specific_ipm":None,"independent_gold":False,
                "canonical_membership_changed":False,"model_or_representative_changed":False})
    if len(result)!=45 or len({scope(r) for r in result})!=45 or used!=set(judges):
        raise ValueError("All 45 distinct archival cases must be classified")
    counts=dict(Counter(r["classification"] for r in result))
    if counts!=CONFIRMED_COUNTS:raise ValueError("Unexpected classifications")
    body={"schema":"interal/6.4.1/provisional-documentary-review/1","counts":counts,
          "source_sha256":PREVIOUS,"judgments_sha256":digest(edits),
          "production_changed":False,"entries":result}
    out.write_text(json.dumps(body,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(counts,ensure_ascii=False))
    return body

def load_review(path,db):
    check_pin(path,PUBLISHED_REVIEW_PIN)
    data=json.loads(path.read_text(encoding="utf-8"))
    if (data["schema"]!="interal/6.4.1/provisional-documentary-review/1" or data["production_changed"] is not False
        or data["source_sha256"]!=PREVIOUS or data["judgments_sha256"]!=digest(HERE/"provisional-evidence-judgments.tsv")
        or len(data["entries"])!=45 or data["counts"]!=CONFIRMED_COUNTS):
        raise ValueError("Invalid documentary review")
    index={}
    for r in data["entries"]:
        k=scope(r)
        if (k in index or r["classification"] not in STATUSES or r["independent_gold"] is not False or
            r["canonical_membership_changed"] is not False or r["model_or_representative_changed"] is not False
            or r["sense_specific_ipm"] is not None or not r["sources"] or not r["finding"]):
            raise ValueError("Invalid documentary review scope")
        row=db.execute("""SELECT family,language,word,lexeme_id,sense_id,split,payload FROM archival_diagnostic WHERE id=?""",(r["id"],)).fetchone()
        if row is None or row[:6]!=(*k[1:],"development") or json.loads(row[6])["gloss"]!=r["gloss"]:
            raise ValueError("Unbound documentary review")
        if positive_freq(db,r["language"],r["word"])!=r["positive_exact_spelling_ipm"]:
            raise ValueError("Changed frequency witness")
        index[k]=r
    if dict(Counter(r["classification"] for r in index.values()))!=CONFIRMED_COUNTS:
        raise ValueError("Review census mismatch")
    return index

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("inputs","previous","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    compile_review(a.inputs,a.previous,a.out)
