"""Owner-approved finite correspondence decisions; no inferred membership or frequency."""
import json
from retrieval import check_pin
from exact_archive import scope

PIN="3725b1ce8aa29d0050ca0672c74e20af84802d2e20e82340664c02535ba390c6"
ALLOWED={("fr","accompagner","13005"),("fr","accompagnement","13006"),
         ("fr","accompagnateur","13007"),("fr","accompagnant","13008"),
         ("it","accompagnare","13050"),("it","accompagnamento","13051"),
         ("it","accompagnatore","13052"),("it","accompagnatrice","13053")}

def load_owner_pagn(path):
    check_pin(path,PIN)
    data=json.loads(path.read_text(encoding="utf-8"))
    rows=data["decisions"]
    if (data["schema"]!="interal/6.4.1/exact-owner-correspondence/1" or data["production_changed"] is not False
        or data["policy"]!="owner-2026-12-02-index" or len(rows)!=len(ALLOWED)
        or {(r["language"],r["word"],r["id"].rsplit(":",1)[-1]) for r in rows}!=ALLOWED):
        raise ValueError("Invalid owner correspondence scope")
    for r in rows:
        rec_id=r["id"].rsplit(":",1)[-1]
        if (scope(r) != ("et11:element:pan","et11:family:pan",r["language"],r["word"],
                 f"et11:lexeme:{rec_id}",f"et11:sense:{rec_id}") or r["national_form"]!="pagn"
            or r["normalized_element"]!="pan" or r["status"]!="admissible" or r["scientific_gold"] is not False
            or not r["source_links"] or not r["requested_gloss"]):
            raise ValueError("Unbound owner correspondence")
    return {scope(r):r for r in rows}

def bind_owner_pagn(db,index):
    for (q,f,l,w,x,s),r in index.items():
        row=db.execute("""SELECT family, language, word, lexeme_id, sense_id, split, payload
            FROM archival_diagnostic WHERE id=?""",(r["id"],)).fetchone()
        if row is None or row[:6]!=(f,l,w,x,s,"development") or json.loads(row[6]).get("gloss")!=r["requested_gloss"]:
            raise ValueError("Owner correspondence no longer matches archival reading: "+r["id"])
    return index
