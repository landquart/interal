"""Opt-in loader for a reviewed, development-only formation overlay."""
import json
from hashlib import sha256
from pathlib import Path
from integrate_stage643_development_ledger import cap_from_base

OVERLAY_PIN = "376804e85b6421a4ed362d43a03c413086bc9d5f54cf7a241d258cd87224a65f"

def load_development_overlay(path, db, archived, reviewed, groups):
    if db is None:
        raise ValueError("development overlay requires locked base")
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=OVERLAY_PIN:
        raise ValueError("development overlay digest changed")
    p=json.loads(raw)
    if p["production_changed"] or p["membership_changed"] or p["frequency_changed"] or p["globally_certified"]:
        raise ValueError("overlay can only document existing development models")
    pending={i:g["old_model"] for g in groups for i in g["scopes_awaiting_current_formative_proof"]}
    out={}
    for q in p["patched_model_rows"]:
        i=q["scope"]
        if i in out or i in reviewed or pending.get(i)!=q["old_model"] or q["frequency_F"] is not None:
            raise ValueError("scope is not pending, or carries frequency")
        rec=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
        if not rec:
            raise ValueError("development scope missing")
        family,lang,word,lexeme,sense,role,old,status,payload=rec
        if status!="derivative_working_only" or role=="base" or old!=q["old_model"] or lang not in ("fr","ru"):
            raise ValueError("development scope not eligible")
        payload=json.loads(payload)
        key=q["model"]; component=q["first_component"]
        if not key.startswith("stage643:model:"+family.split(":")[-1]+":"+lang+":") or not component:
            raise ValueError("model key drift")
        bind=dict(scope=i,old_model=old,family=family,language=lang,word=word,lexeme=lexeme,sense=sense,role=role,
            base_status=status,gloss=payload["gloss"],documented_model=key,documented_first_component=component,
            authority="exact_confirmed_archive_scope",frequency_F=None,development_only=True,
            evidence_lane="eight_stream_reconciled_development_formation")
        bind["spelling_upper_F"]=cap_from_base(archived(db,bind,old))
        out[i]=bind
    if len(out)!=p["records"]: raise ValueError("scope loss")
    return out

EN_ES_IT_PIN="6e3eeb79db46ed3b14c0b854d9f0425557bd729e687cda434917a26a6f9a16f1"

def load_en_es_it_development(path, db, archived, reviewed, groups):
    if db is None:
        raise ValueError("EN/ES/IT formation overlay requires locked base")
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=EN_ES_IT_PIN:
        raise ValueError("EN/ES/IT development packet digest changed")
    p=json.loads(raw)
    if any(p[k] for k in ("production_changed","membership_changed","frequency_changed",
                           "global_representative_certified","applied_to_experimental_registry")):
        raise ValueError("EN/ES/IT packet authority drift")
    pending={i:g["old_model"] for g in groups for i in g["scopes_awaiting_current_formative_proof"]}
    out={}
    for q in p["records"]:
        i=q["scope"];old=q["old_model"];la=q["language"];family=q["family"]
        if (i in reviewed or i in out or pending.get(i)!=old or not q["development_only"] or
            q["frequency_F"] is not None or la not in ("en","es","it")):
            raise ValueError("EN/ES/IT scope is not a pending development binding")
        r=db.execute("select role,status,model_id from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
        if not r or r[0]=="base" or r[1:]!=("derivative_working_only",old):
            raise ValueError("EN/ES/IT development scope not eligible")
        key=q["documented_model"];component=q["documented_first_component"]
        if not key.startswith("stage643:model:"+family.split(":")[-1]+":"+la+":") or not component:
            raise ValueError("EN/ES/IT model key drift")
        bind={**q,"gloss":q["archived_gloss"],"base_status":r[1],"role":r[0],"authority":"exact_confirmed_archive_scope",
              "evidence_lane":"eight_stream_reconciled_en_es_it_formation"}
        bind["spelling_upper_F"]=cap_from_base(archived(db,bind,old))
        out[i]=bind
    if len(out)!=p["bindings"]: raise ValueError("EN/ES/IT scope loss")
    return out
