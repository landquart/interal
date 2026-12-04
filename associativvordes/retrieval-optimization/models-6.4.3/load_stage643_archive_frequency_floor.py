"""Opt-in original corpus floors for exactly identified, already documented development lexemes."""
import json, math
from hashlib import sha256
from pathlib import Path
from integrate_stage643_development_ledger import cap_from_base
from load_stage643_reviewed_frequency_batches import (
    provenance, verified_russian_dual_pos, WEB_LOCK,
)
SHA = "f990e7ab61026f324b51a55c1882f7ba173441a1efcd6400dd4ddb9d87e55d1c"
BLOCK = "fdf0b65a558cd83e9f6c57edbbfa06cd231ea3fbd1735ced6fe5f95b456726fc"
REG = "0b2043d8624dc6ca39d702dc599310f6055ec13a8733f7e38b9b95af79433966"
LOCK = {
    "et11:membership:507": ("lexique", "adj", "Qui est écrit à la main, par opposition à ce qui est imprimé, ou copié à la machine."),
    "et11:membership:10951": ("ru_dual_pos", "noun", "инструментальная соната"),
}

def load(path, db, reviewed, pending, bound, permitted):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest()!=SHA or db is None:
        raise ValueError("archive frequency packet not checksum-approved or no base")
    p = json.loads(raw)
    if (p["frozen_archived_blocker_sha256"], p["frozen_registry_sha256"], p["source_lock_sha256"]) != (BLOCK,REG,WEB_LOCK) or not p["original_archive_replayed"] or any(p[k] for k in ("global_representative_certified","production_changed","applied_to_experimental_registry")):
        raise ValueError("archive frequency provenance or permission drift")
    result, lanes = {}, {}
    for q in p["rows"]:
        sid = q["scope"]
        if sid not in LOCK or sid in bound or sid not in pending or sid in result or sid not in reviewed:
            raise ValueError(f"archive frequency proof is not an unmeasured bound development scope: {sid}, {sid in bound=}, {sid in pending=}, {sid in reviewed=}")
        old = reviewed[sid]
        if (any(old[k]!=q[k] for k in ("family","lexeme","sense","language","word")) or
                (old["documented_model"],old["documented_first_component"])!=(q["model"],q["first_component"]) or
                not q["frequency_is_lemma_not_specific_sense"] or not q["working_only"] or
                old["authority"] not in permitted or old.get("role")=="base" or old.get("owner_derivative_rank_exclusion") or old.get("frequency_F") is not None):
            raise ValueError("archived development model identity drift")
        lane,pos,gloss = LOCK[sid]
        a = db.execute("select payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and role<>'base' and family=? and language=? and word=? and lexeme_id=? and sense_id=?",(sid,*(q[k] for k in ("family","language","word","lexeme","sense")))).fetchone()
        if not a or json.loads(a[0])["gloss"]!=gloss or json.loads(a[0])["source_status"]!="confirmed":
            raise ValueError("frozen development reading drift")
        sp, = db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(q["language"],q["word"])).fetchone()
        sp = json.loads(sp); cap = cap_from_base(sp)
        if lane=="lexique":
            ipm, weight = provenance(q,lane,pos)
            norm=sp["categories"]["normative"]; ob,=[r for r in sp["observations"] if r["source"]==q["source"]]; hit,=ob["hits"]
            if norm["sourceIds"]!=[q["source"]] or not math.isclose(norm["weight"],weight) or hit["match"]!="exact" or hit["spelling"]!=q["word"] or not 0<ipm<=hit["ipm"]:
                raise ValueError("approved Lexique record drift")
            expected = (weight*min(100,100*math.log1p(ipm)/math.log(301)),cap)
        else:
            head=q["lexical_head"]; ((slot,_),)=head["slots"]
            metadata={k:head[k] for k in ("line","raw_sha256")}
            metadata.update(slot=slot,native_edition_sha256=head["edition_sha256"])
            # This head is separately verified by the pinned original-corpus audit, not inferred from the model.
            expected = verified_russian_dual_pos({**q,"lexical_head":{**head,"slot":slot}},{"source":metadata},pos)
        lo,hi=q["F"]
        if not 0<lo<=hi<=min(cap+1e-8,100) or not all(math.isclose(x,y,abs_tol=1e-9,rel_tol=1e-12) for x,y in zip(expected,(lo,hi))):
            raise ValueError("inconsistent locked archive frequency interval")
        result[sid] = q["F"]; lanes[sid]=lane
    if set(result)!=LOCK.keys():
        raise ValueError("archive frequency scope loss")
    return result,lanes
