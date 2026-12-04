"""Rebind literal lowercase German adjective; keep all uppercase noun heads separate."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv,gzip,json,sqlite3
from inventory_model_frequency_scopes import digest
from recover_dlex_tagged_lemma_frequency import N,TYPE,SID,LEMMA_SHA
from recover_sharoff_ru_pos_strata import rounded_ipm
from review_frequency_model_frontier import recalc
from integrate_stage643_development_ledger import cap_from_base

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
MODEL="33b44683c9095701881db991c2400a2d587d7af43f0c5d8c5a6f0d139f032272"
NATIVE="e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520"
CFG="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"
APP="250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4"
SNAP="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
SCOPE="et11:membership:10776"
WORD="solitär"
LINE=85877

def run(base,model,native,cfg,approved,original,blockers,out):
    expected=(BASE,MODEL,NATIVE,CFG,APP,LEMMA_SHA)
    if tuple(digest(p) for p in (base,model,native,cfg,approved,original))!=expected:raise ValueError("fixed evidence drift")
    b=gzip.decompress(blockers.read_bytes())
    if sha256(b).hexdigest()!=SNAP:raise ValueError("current pending replay changed")
    m,=[r for r in json.loads(model.read_bytes())["records"] if r["scope"]==SCOPE]
    pool,=[r for r in map(json.loads,b.splitlines()) if SCOPE in r["scopes_awaiting_typed_frequency_proof"]]
    if pool["first_actual_blocker"]!="original_lexeme_frequency_unresolved" or pool["model_keys"]!=[m["documented_model"]]:
        raise ValueError("archive model no longer pending that frequency")
    originals=[]
    with original.open(encoding="utf-8-sig",newline="") as f:
        for i,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if r["lem_cit"].casefold()==WORD.casefold():originals.append((i,r["lem_cit"],int(r["lem_freq_abs"]),r["lem_freq_nor"]))
    if i!=1818746 or originals!=[(LINE,WORD,32,"0.261602527871767"),(131044,"Solitär",17,"0.138976342931876")]:
        raise ValueError("original morphology resource no longer has one literal case-identical lemma row")
    ipm=rounded_ipm(32,N)
    entries=[(rank,w,val) for rank,rec in json.loads(approved.read_bytes(),parse_float=Decimal).items() for w,val in rec.items() if w.casefold()==WORD.casefold()]
    if entries!=[("52436","solitär",ipm)]:raise ValueError("published lowercased row is not uniquely the original lemma")
    ref=m["source"]; heads=[]
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if WORD.encode() not in b and WORD.title().encode() not in b:continue
            n=json.loads(b);w=n.get("word","")
            if n.get("lang_code")!="de" or w.casefold()!=WORD.casefold():continue
            slots=[(j,s["glosses"]) for j,s in enumerate(n["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:heads.append((i,w,n["pos"],sha256(b).hexdigest(),slots))
    a=[h for h in heads if h[1]==WORD]
    b=[h for h in heads if h[1]!=WORD]
    if i!=371793 or a!=[(ref["line"],WORD,"adj",ref["raw_sha256"],[(ref["slot"],[m["gloss"]]),(1,["single"])])]:
        raise ValueError("competing lowercase lexical head")
    if len(b)!=2 or [(h[1],h[2]) for h in b]!=[("Solitär","noun"),("Solitär","noun")]:
        raise ValueError("case-distinguished noun controls changed")
    c={a["id"]:a for a in json.loads(cfg.read_bytes())["sources"]}
    if c[SID]["sha256"]!=APP or c[SID]["lemmatization"]!="lem.tsv":raise ValueError("wrong normative corpus basis")
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        r=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='de' and word=?",(SCOPE,WORD)).fetchone()
        if not r or r[:3]!=(m["family"],m["lexeme"],m["sense"]) or json.loads(r[3])["gloss"]!=m["gloss"]:raise ValueError("exact archived identity changed")
        p,=db.execute("select payload from spelling_frequency where language='de' and word=? and mode='exact'",(WORD,)).fetchone()
    p=json.loads(p); obs=[]
    for o in p["observations"]:
        a=o["source"]; lo=0;hi=None if any(z["match"]!="exact" for z in o["hits"]) else o["upper_IPM"]
        if a==SID:
            h,=o["hits"]
            if (h["match"],h["spelling"],h["rank"],Decimal(str(h["ipm"])))!=("exact","solitär","52436",ipm):
                raise ValueError("base spelling differs from independently replayed published lowercase row")
            lo=float(ipm)
        obs.append(dict(source=a,ipm=[lo,hi]))
    F,_=recalc(obs,c)
    if not 0<F[0]<=F[1]<=cap_from_base(p)+1e-8:raise ValueError("unapproved bound")
    record={k:m[k] for k in ("scope","family","language","word","lexeme","sense")}
    record.update(model=m["documented_model"],first_component=m["documented_first_component"],F=F,typed_corpus_ipm=str(ipm),
        source=SID,source_sha256=APP,original_case_lexical_locus=[LINE,WORD,32,"0.261602527871767"], excluded_uppercase_noun_locus=[131044,"Solitär",17,"0.138976342931876"],original_lemma_sha256=LEMMA_SHA,
        original_lemma_release="https://zenodo.org/records/15264903",raw_normalizer=N,spelling_frequency_observations=obs,
        lexical_head=dict(line=ref["line"],raw_sha256=ref["raw_sha256"],edition_sha256=NATIVE,pos="adj"),
        lexical_editorial="https://www.duden.de/rechtschreibung/solitaer",
        frequency_is_lemma_not_specific_sense=True,working_only=True,original_token_POS_claimed=False)
    packet=dict(model_packet_pins={model.name:MODEL},source_lock_sha256=CFG,pending_sha256=SNAP,rows=[record],
        original_archive_member="dlex/data/lem.tsv",original_archive_member_crc32="e7b13cf0",
        production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False,original_archive_replayed=True)
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(F)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","model","native","cfg","approved","original","blockers","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
