"""Rebind a frozen exact web lemma count to independently checked English animosity."""
from argparse import ArgumentParser
import json,gzip,math,sqlite3
from pathlib import Path
from hashlib import sha256
from verify_stage643_altercation_floor import BASE,CFG,IDS,PINS,pin,scans
from integrate_stage643_development_ledger import cap_from_base

MODEL="e31e662d91f519147e863822c85bfa053e95eb006ea97798ab86b820e3d2b9e8"
BLOCK="e2e68591bb882ab58f93def10f9cab9c9988ae664fcf48052d2341fdfacc82c4"
SOURCE_PIN="4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b"
PUBLISHER="https://www.merriam-webster.com/dictionary/animosity"
WORD="animosity"
SCOPE="et11:membership:1782"

def run(base,cfg,approved,native,blockers,model,out):
    for p,h in ((base,BASE),(cfg,CFG),(approved,SOURCE_PIN),(model,MODEL)):
        pin(p,h)
    sid=IDS["en"]; s,=[x for x in json.loads(cfg.read_text())["sources"] if x["id"]==sid]
    if (s["sha256"],s["category"],s["lemmatization"])!=(SOURCE_PIN,"web","native lemma unigrams"):
        raise ValueError("unapproved source")
    b=gzip.decompress(blockers.read_bytes())
    if sha256(b).hexdigest()!=BLOCK:
        raise ValueError("wrong active blocker export")
    g,=[g for g in map(json.loads,b.splitlines()) if SCOPE in g["scopes_awaiting_typed_frequency_proof"]]
    q,=[r for r in json.loads(model.read_bytes())["records"] if r["scope"]==SCOPE]
    if (g["first_actual_blocker"]!="original_lexeme_frequency_unresolved" or g["model_keys"]!=[q["documented_model"]]
            or g["old_model"]!=q["old_model"] or g["scopes_awaiting_typed_frequency_proof"]!=[SCOPE]):
        raise ValueError("scope is no longer the sole frequency blocker")
    h,=scans(native,"en",{WORD})[WORD]; ref=q["source"]
    if (h["line"],h["sha256"],h["pos"],h["spelling"],h["slots"])!=(ref["line"],ref["raw_sha256"],"noun",WORD,[(ref["slot"],[q["gloss"]])]) or not h["etymology"]:
        raise ValueError("absent or competing head")
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        b=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='en' and word=?",(SCOPE,WORD)).fetchone()
        if not b or b[:3]!=(q["family"],q["lexeme"],q["sense"]) or json.loads(b[3])["gloss"]!=q["gloss"]:
            raise ValueError("exact archived identity changed")
        p,=db.execute("select payload from spelling_frequency where language='en' and word=? and mode='exact'",(WORD,)).fetchone()
    p=json.loads(p); lane,=[r for r in p["observations"] if r["source"]==sid];hit,=lane["hits"]
    w=p["categories"]["web"]
    if ((hit["match"],hit["spelling"],hit["ipm"])!=("exact",WORD,.88709) or w["sourceIds"]!=[sid]
            or not math.isclose(w["weight"],1/3,abs_tol=1e-12)
            or json.loads(approved.read_bytes()).get(hit["rank"])!={WORD:hit["ipm"]}):
        raise ValueError("exact unigrams source row changed")
    lo=(1/3)*min(100,100*math.log1p(hit["ipm"])/math.log(301)); hi=cap_from_base(p)
    if not 0<lo<=hi<=100:
        raise ValueError("incompatible interval")
    r={k:q[k] for k in ("scope","family","language","word","lexeme","sense")}
    r.update(model=q["documented_model"],first_component=q["documented_first_component"],F=[lo,hi],
        frequency_is_lemma_not_specific_sense=True,working_only=True,editorial=PUBLISHER,
        source=sid,source_sha256=SOURCE_PIN,rank=hit["rank"],lower_ipm=hit["ipm"],
        lexical_head_review=[{**h,"edition":"en","dictionary_sha256":PINS["en"][0]}])
    packet=dict(model_packet_sha256=MODEL,source_lock_sha256=CFG,pending_sha256=BLOCK,approved_lemma_list_replayed=True,
        originally_published_unigram_archive_replayed=False,applied_to_experimental_registry=False,rows=[r],
        production_changed=False,global_representative_certified=False)
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(r["F"])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","cfg","approved","native","blockers","model","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
