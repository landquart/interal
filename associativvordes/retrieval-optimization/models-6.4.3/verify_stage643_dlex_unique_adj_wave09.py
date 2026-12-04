"""Rebind exact case and unique lexical German adjective head to original dlexDB rows."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv,gzip,json,math,re,sqlite3
from inventory_model_frequency_scopes import digest
from recover_dlex_tagged_lemma_frequency import N,SID,LEMMA_SHA
from recover_sharoff_ru_pos_strata import rounded_ipm
from review_frequency_model_frontier import recalc
from integrate_stage643_development_ledger import cap_from_base
from verify_stage643_lumineszenz_dlex_floor import BASE,CFG,APP

NATIVE="3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe"
SNAP="8ce0074a02948b4d34e2357cf64b2f14803a1394ca19b400bf4ea9adfa75381f"
MODELS={
    "stage643-german-wave05-editorial-models.json":"188ba346d887dde4be15287d7c5ac7a3fc48ba7fdb6ee1689d3766514e74dd38",
    "stage643-ende-wave06-editorial-models.json":"88783e6233581e619efe8ba2f3a8dfcd26713fb61cfd33bd1e472880486bda9e",
}
CASES={
    "suspekt":("et11:membership:10986",(37485,"suspekt",103,"0.84203313658725"),"26025","https://www.duden.de/rechtschreibung/suspekt"),
    "präventiv":("et11:membership:1028",(44821,"präventiv",81,"0.66218139867541"),"30242","https://www.duden.de/rechtschreibung/praeventiv"),
}

def run(base,work,native,cfg,approved,original,blockers,out):
    expected=(BASE,NATIVE,CFG,APP,LEMMA_SHA)
    if tuple(digest(p) for p in (base,native,cfg,approved,original))!=expected:raise ValueError("fixed evidence drift")
    b=gzip.decompress(blockers.read_bytes())
    if sha256(b).hexdigest()!=SNAP:raise ValueError("current pending replay changed")
    model_loci={}
    for name,pin in MODELS.items():
        p=work/name
        if digest(p)!=pin:raise ValueError("model packet lock mismatch")
        for r in json.loads(p.read_bytes())["records"]:
            w=r["word"]
            if w not in CASES or r["scope"]!=CASES[w][0]:continue
            if w in model_loci:raise ValueError("model packet overlap")
            model_loci[w]=r
    blocks={i:r for r in map(json.loads,b.splitlines()) for i in r["scopes_awaiting_typed_frequency_proof"]}
    heads={w:[] for w in CASES}; originals={w:[] for w in CASES}
    with original.open(encoding="utf-8-sig",newline="") as f:
        for i,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            w=r["lem_cit"]; k=w.casefold()
            if k in CASES:originals[k].append((i,w,int(r["lem_freq_abs"]),r["lem_freq_nor"]))
    if i!=1818746:raise ValueError("incomplete original corpus pass")
    rx=re.compile(br'^\{"word":\s*("(?:[^"\\]|\\.)*")')
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            h=rx.match(b)
            if h and json.loads(h[1]).casefold() not in CASES:continue
            r=json.loads(b); w=r.get("word",""); k=w.casefold()
            if r.get("lang_code")!="de" or k not in CASES:continue
            slots=[(j,s["glosses"]) for j,s in enumerate(r["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:heads[k].append((i,w,r["pos"],sha256(b).hexdigest(),slots))
    freq=json.loads(approved.read_bytes(),parse_float=Decimal)
    c={x["id"]:x for x in json.loads(cfg.read_bytes())["sources"]}
    if c[SID]["sha256"]!=APP or c[SID]["lemmatization"]!="lem.tsv":raise ValueError("wrong normative corpus basis")
    records=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for w,(scope,loc,rank,editorial) in CASES.items():
            m=model_loci[w];ref=m["source"]; g=blocks[scope]
            if g["first_actual_blocker"]!="original_lexeme_frequency_unresolved" or g["model_keys"]!=[m["documented_model"]]:raise ValueError("archive model no longer pending that frequency")
            if ref["native_edition_sha256"]!=NATIVE or ref["publisher"]!=editorial or ref["identity_bridge"] is not None or heads[w]!=[(ref["line"],w,"adj",ref["raw_sha256"],[(ref["slot"],[m["gloss"]])])] or originals[w]!=[loc]:
                raise ValueError("ambiguous head/case or model-reading drift")
            ipm=rounded_ipm(loc[2],N)
            count_rows=[(k,w1,ipm1) for k,v in freq.items() for w1,ipm1 in v.items() if w1.casefold()==w]
            if count_rows!=[(rank,w,ipm)]:raise ValueError("different published lemma")
            a=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and role<>'base' and language='de' and word=?",(scope,w)).fetchone()
            if not a or a[:3]!=(m["family"],m["lexeme"],m["sense"]) or json.loads(a[3])["gloss"]!=m["gloss"]:raise ValueError("archived reading drift")
            p,=db.execute("select payload from spelling_frequency where language='de' and word=? and mode='exact'",(w,)).fetchone()
            p=json.loads(p);obs=[]
            for o in p["observations"]:
                s=o["source"];lo=0;hi=None if any(z["match"]!="exact" for z in o["hits"]) else o["upper_IPM"]
                if s==SID:
                    h,=o["hits"];lo=float(ipm)
                    if (h["match"],h["spelling"],h["rank"],Decimal(str(h["ipm"])))!=("exact",w,rank,ipm):raise ValueError("base spelling differs from independently replayed published list")
                obs.append(dict(source=s,ipm=[lo,hi]))
            F,_=recalc(obs,c)
            if not 0<F[0]<=F[1]<=cap_from_base(p)+1e-8:raise ValueError("unapproved bound")
            row={k:m[k] for k in ("scope","family","language","word","lexeme","sense")}
            row.update(model=m["documented_model"],first_component=m["documented_first_component"],F=F,typed_corpus_ipm=str(ipm),
                source=SID,source_sha256=APP,original_case_lexical_locus=loc,original_lemma_sha256=LEMMA_SHA,
                original_lemma_release="https://zenodo.org/records/15264903",raw_normalizer=N,spelling_frequency_observations=obs,
                lexical_head=dict(line=ref["line"],raw_sha256=ref["raw_sha256"],edition_sha256=NATIVE,pos="adj"),
                lexical_editorial=editorial,unique_casefolded_original_lemma=True,frequency_is_lemma_not_specific_sense=True,
                working_only=True,original_token_POS_claimed=False)
            records.append(row)
    result=dict(model_packet_pins=MODELS,source_lock_sha256=CFG,pending_sha256=SNAP,rows=records,
        original_archive_member="dlex/data/lem.tsv",original_archive_member_crc32="e7b13cf0",
        production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False,original_archive_replayed=True)
    out.write_text(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["scope"],a["F"]) for a in records])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","work","native","cfg","approved","original","blockers","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
