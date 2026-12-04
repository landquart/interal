"""Reproduce typed RNC/ruWaC lower bounds for two archival Russian noun heads."""
from argparse import ArgumentParser
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import gzip,json,re,sqlite3
from inventory_model_frequency_scopes import digest
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm,read_rows,approved_values
from review_frequency_model_frontier import recalc
from integrate_stage643_development_ledger import cap_from_base

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
RU="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
CFG="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"
SNAP="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
MODEL_PINS={
 "stage643-short-russian-reviewed-models-01.json":"1e6a47ce93eccab5a3d3b957416d6925cec7b1ff87d4a7d2de51689235ac1330",
 "stage643-russian-companions-reviewed-models-02.json":"1e47a9f32e44055c3097c64485d77f6da7159f06190e9a790eb6969fdb7d6bec",
}
CASES={
 "et11:membership:12294":("дистрибьютор","distributor (intermediary between manufacturer and reseller)",
    {"rnc":(18192,"s",219,"18780","3.409020"),"ruwac":(12742,"n",9911,"11264","6.766036")}),
 "et11:membership:12558":("диверсификация","diversification (act of diversifying)",
    {"rnc":(16367,"s",285,"15820","4.436396"),"ruwac":(23024,"n",3727,"21319","2.544346")}),
}

def run(base,native,blockers,models,cfg,approved,original,out):
    if (digest(base),digest(native),digest(cfg))!=(BASE,RU,CFG):raise ValueError("archive, dictionary or frequency configuration changed")
    z=gzip.decompress(blockers.read_bytes())
    if sha256(z).hexdigest()!=SNAP:raise ValueError("pending set hash drift")
    pending={i:r["model_keys"] for r in map(json.loads,z.splitlines()) if r["first_actual_blocker"]=="original_lexeme_frequency_unresolved" and r["language"]=="ru"
             for i in r["scopes_awaiting_typed_frequency_proof"]}
    entries={}
    for name,pin in MODEL_PINS.items():
        p=models/name
        if digest(p)!=pin:raise ValueError("model packet changed")
        entries.update({r["scope"]:r for r in json.loads(p.read_bytes())["records"] if r["scope"] in CASES})
    if set(entries)!=set(CASES):raise ValueError("incorrect model set")
    words={r[0] for r in CASES.values()}
    rx=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(t.encode() for t in sorted(words))+rb')"')
    heads=defaultdict(list)
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if not rx.search(b):continue
            r=json.loads(b);n=r.get("word")
            if n not in words or r.get("lang_code")!="ru" or r.get("pos")!="noun":continue
            slots=[(j,s["glosses"]) for j,s in enumerate(r["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:heads[n].append((i,sha256(b).hexdigest(),slots))
    if i!=443260:raise ValueError("native dictionary census incomplete")
    settings={x["id"]:x for x in json.loads(cfg.read_bytes())["sources"]}
    typed={}
    for k,s in SOURCES.items():
        p=original/(s["stem"]+".tsv.xz"); ap=approved/"ru"/s["approved"];id="ru/"+s["approved"]
        if (digest(p),digest(ap))!=(s["sha256"],settings[id]["sha256"]):raise ValueError("corpus edition lock differs")
        raw,record_count=read_rows(p,words); vals=approved_values(ap)
        if record_count!={"rnc":55425,"ruwac":493246}[k]:raise ValueError("corpus census incomplete")
        for scope,(word,_,cases) in CASES.items():
            line,tag,n,rank,ipm=cases[k];ipm=Decimal(ipm)
            if raw[word]!=[(line,tag,n)] or vals[word]!=(rank,ipm) or tag!=s["tags"]["noun"] or ipm!=rounded_ipm(n,s["denominator"]):
                raise ValueError("literal original POS corpus row does not reproduce approved exact spelling")
            typed.setdefault(scope,{})[id]=(ipm,line,tag,n,rank,s["sha256"],s["denominator"])
    outrows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for scope,(word,local_gloss,_) in CASES.items():
            r=entries[scope]; m=r["documented_model"]; ref=r["source"]
            if pending.get(scope)!=[m] or r["word"]!=word or r["language"]!="ru":raise ValueError("scope not pending this documented model")
            ((line,h,[(slot,gloss)]),)=heads[word]
            if (line,h,slot,RU)!=(ref["line"],ref["raw_sha256"],ref["slot"],ref["native_edition_sha256"]) or gloss!=[local_gloss]:
                raise ValueError("exact monolexemic native noun head does not match model scope")
            x=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='ru' and word=?",(scope,word)).fetchone()
            if not x or x[:3]!=(r["family"],r["lexeme"],r["sense"]) or json.loads(x[3])["gloss"]!=r["gloss"]:raise ValueError("archive identity drift")
            p,=db.execute("select payload from spelling_frequency where language='ru' and word=? and mode='exact'",(word,)).fetchone()
            p=json.loads(p); obs=[]; proofs=[]
            for q in p["observations"]:
                id=q["source"]; lo=0;hi=None if any(z["match"]!="exact" for z in q["hits"]) else q["upper_IPM"]
                if id in typed[scope]:
                    ipm,nline,tag,n,rank,source_sha,denom=typed[scope][id]
                    hit,=q["hits"]
                    if (hit["match"],hit["spelling"],hit["rank"],Decimal(str(hit["ipm"])))!=("exact",word,rank,ipm):
                        raise ValueError("typed evidence does not reconcile to historical spelling control")
                    lo=float(ipm)
                    proofs.append(dict(source=id,exact_IPM=str(ipm),source_sha256=source_sha,POS_tag=tag,original_loci=[[nline,tag,n]],denominator=denom,rank=rank))
                obs.append(dict(source=id,ipm=[lo,hi]))
            F,_=recalc(obs,settings)
            if len(proofs)!=2 or not 0<F[0]<=F[1]<=cap_from_base(p)+1e-8:raise ValueError("unapproved frequency or cap conflict")
            outrows.append(dict(scope=scope,family=r["family"],language="ru",word=word,lexeme=r["lexeme"],sense=r["sense"],
                model=m,first_component=r["documented_first_component"],F=F,typed_corpus_counts=proofs,
                spelling_frequency_observations=obs,lexical_head=dict(line=line,slot=slot,raw_sha256=h,edition_sha256=RU,pos="noun"),
                lexical_publisher=ref["publisher"],frequency_is_lemma_not_specific_sense=True,working_only=True))
    packet=dict(model_packet_pins=MODEL_PINS,source_lock_sha256=CFG,pending_sha256=SNAP,rows=outrows,production_changed=False,
        global_representative_certified=False,applied_to_experimental_registry=False,original_archive_replayed=True,
        held={"сектор":"Target noun shares POS with distinct sphere/department reading.",
              "диверсия":"A distinct older military-deception reading appears in historical dictionaries; no whole noun counts allocated.",
              "дистрибутивный":"No reconciled RNC adjective-only row; ruWaC adjective bin does not split linguistic and other domains."})
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in outrows])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("base","native","blockers","models","cfg","approved","original","out"):p.add_argument("--"+a,type=Path,required=True)
    run(**vars(p.parse_args()))
