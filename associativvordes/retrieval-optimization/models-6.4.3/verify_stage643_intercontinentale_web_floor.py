"""Rebind exact frozen Italian web count to the sole intercontinentale adjective."""
from argparse import ArgumentParser
import json,gzip,math,sqlite3
from pathlib import Path
from hashlib import sha256
from verify_stage643_altercation_floor import BASE,CFG,IDS,PINS,pin,scans
from integrate_stage643_development_ledger import cap_from_base
MODEL="91de70a460669cdac12a1ba6d7398b67d705ab57dae55e8e2b423994a88761a8"
BLOCK="344a416c62f23ac7cd0ba3c724ecbf5740ba5eabe7ead3710df66fd68ce8d3d2"
SOURCE_PIN="aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1"
PUBLISHER="https://www.treccani.it/vocabolario/intercontinentale/"
WORD="intercontinentale"
SCOPE="et11:membership:428"
NATIVE={
 "it":(24793,"75faa7b6676139e3ec267bb9b65685ed7d817dbf30eef8c32f00123179a54f79","intercontinental"),
 "it-native":(34628,"ea42ebc05d3f8c0d8d676e71d6503f9a5ebf8aa23985657c17dc131d909d2cf7","che va da un continente all'altro"),
}

def run(base,cfg,approved,native,supplement,blockers,model,out):
    for p,h in ((base,BASE),(cfg,CFG),(approved,SOURCE_PIN),(model,MODEL)):
        pin(p,h)
    sid=IDS["it"]; s,=[x for x in json.loads(cfg.read_text())["sources"] if x["id"]==sid]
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
    heads=[]
    for e,path in (("it",native),("it-native",supplement)):
        line,raw,gloss=NATIVE[e]; h,=scans(path,e,{WORD})[WORD]
        if (h["line"],h["sha256"],h["pos"],h["spelling"],h["slots"])!=(line,raw,"adj",WORD,[(0,[gloss])]):
            raise ValueError("absent or competing head")
        heads.append({**h,"edition":e,"dictionary_sha256":PINS[e][0]})
    ref=q["source"]
    if not any((h["dictionary_sha256"],h["line"],h["sha256"],h["slots"])==(ref["native_edition_sha256"],ref["line"],ref["raw_sha256"],[(ref["slot"],[q["gloss"]])]) for h in heads):
        raise ValueError("archived formative head not exactly verified")
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        b=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='it' and word=?",(SCOPE,WORD)).fetchone()
        if not b or b[:3]!=(q["family"],q["lexeme"],q["sense"]) or json.loads(b[3])["gloss"]!=q["gloss"]:
            raise ValueError("exact archived identity changed")
        p,=db.execute("select payload from spelling_frequency where language='it' and word=? and mode='exact'",(WORD,)).fetchone()
    p=json.loads(p); lane,=[r for r in p["observations"] if r["source"]==sid];hit,=lane["hits"]
    w=p["categories"]["web"]
    if ((hit["match"],hit["spelling"],hit["ipm"])!=("exact",WORD,1.575759) or w["sourceIds"]!=[sid]
            or not math.isclose(w["weight"],.5,abs_tol=1e-12)
            or json.loads(approved.read_bytes()).get(hit["rank"])!={WORD:hit["ipm"]}):
        raise ValueError("exact unigram row changed")
    lo=.5*min(100,100*math.log1p(hit["ipm"])/math.log(301)); hi=cap_from_base(p)
    if not 0<lo<=hi<=100:
        raise ValueError("incompatible interval")
    r={k:q[k] for k in ("scope","family","language","word","lexeme","sense")}
    r.update(model=q["documented_model"],first_component=q["documented_first_component"],F=[lo,hi],
        frequency_is_lemma_not_specific_sense=True,working_only=True,editorial=PUBLISHER,
        source=sid,source_sha256=SOURCE_PIN,rank=hit["rank"],lower_ipm=hit["ipm"],lexical_head_review=heads)
    packet=dict(model_packet_sha256=MODEL,source_lock_sha256=CFG,pending_sha256=BLOCK,approved_lemma_list_replayed=True,
        originally_published_unigram_archive_replayed=False,applied_to_experimental_registry=False,rows=[r],
        production_changed=False,global_representative_certified=False)
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(r["F"])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","cfg","approved","native","supplement","blockers","model","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
