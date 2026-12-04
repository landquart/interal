"""Reproduce typed RNC/ruWaC intervals for four exact Russian lexical heads."""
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
SNAP="f8b0e35da7cfb608ec683104bf70a4d31b4a03aee76969f99cf25b6646a944c5"
MODEL_PINS={'stage643-russian-editorial-followup-models-08.json': '1f21e9d999b68a8f09eb59c02a3efe21a6f6f08769f0825189ac902e2e7e8a24', 'stage643-russian-editorial-reviewed-models-08.json': '6be8f88614adcc17be176ea5d84c61fcc21f8218d196ee8cbf3c04a510577e96', 'stage643-russian-editorial-reviewed-models-06.json': '8f78f43392aa837607ee1a28c200b75ca6caf2e281e4ea8172ee3d0ab546fdb2', 'stage643-russian-editorial-followup-models-09.json': '52baf1cc8c6f996e98ada1817e94cc9cbc61e7e13614e46d872e54ad62e4e349', 'stage643-russian-editorial-branches-reviewed-models-04.json': '7850bc3de8762d7b5483b3c626322fa05b86d88ab658ecdc95b4d0bf958d0a41'}
CASES={'et11:membership:9757': ('реквизиция', 'confiscation, requisition', {'rnc': [51069, 's', 40, '45269', '0.622652'], 'ruwac': [59785, 'n', 790, '52184', '0.539317']}), 'et11:membership:3250': ('конкретизация', 'concretization, detailing, specification (process of making something more specific), clarification', {'rnc': [24785, 's', 131, '25750', '2.039185'], 'ruwac': [35003, 'n', 1859, '32263', '1.269101']}), 'et11:membership:8632': ('пассивность', 'passiveness, passivity', {'rnc': [20548, 's', 187, '20784', '2.910898'], 'ruwac': [23297, 'n', 3620, '21676', '2.471300']}), 'et11:membership:8633': ('пациент', 'patient', {'rnc': [3157, 's', 2921, '2724', '45.469164'], 'ruwac': [2390, 'n', 90453, '2118', '61.750407']}), 'et11:membership:4487': ('трансформировать', 'to transform, to convert', {'rnc': [16239, 'v', 268, '16525', '4.171769'], 'ruwac': [18234, 'v', 5174, '17305', '3.532184']})}
EDITORIAL={w:"https://lexicography.online/explanatory/kuznetsov/"+w[0]+"/"+w for w,_,_ in CASES.values()}
POS={'реквизиция': 'noun', 'конкретизация': 'noun', 'пассивность': 'noun', 'пациент': 'noun', 'трансформировать': 'verb'}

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
            if n not in words or r.get("lang_code")!="ru" or r.get("pos") not in {POS[n],"name"}:continue
            slots=[(j,s["glosses"]) for j,s in enumerate(r["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:heads[n].append((i,sha256(b).hexdigest(),r["pos"],slots))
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
            if raw[word]!=[(line,tag,n)] or vals[word]!=(rank,ipm) or tag!=s["tags"][POS[word]] or ipm!=rounded_ipm(n,s["denominator"]):
                raise ValueError("literal original POS corpus row does not reproduce approved exact spelling")
            typed.setdefault(scope,{})[id]=(ipm,line,tag,n,rank,s["sha256"],s["denominator"])
    outrows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for scope,(word,local_gloss,_) in CASES.items():
            r=entries[scope]; m=r["documented_model"]; ref=r["source"]
            if pending.get(scope)!=[m] or r["word"]!=word or r["language"]!="ru":raise ValueError("scope not pending this documented model")
            ((line,h,pos,[(slot,gloss)]),)=heads[word]
            if (line,h,slot,RU)!=(ref["line"],ref["raw_sha256"],ref["slot"],ref["native_edition_sha256"]) or gloss!=[local_gloss] or pos!=POS[word]:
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
                spelling_frequency_observations=obs,lexical_head=dict(line=line,slot=slot,raw_sha256=h,edition_sha256=RU,pos=pos),
                lexical_publisher=EDITORIAL[word],frequency_is_lemma_not_specific_sense=True,working_only=True))
    packet=dict(model_packet_pins=MODEL_PINS,source_lock_sha256=CFG,pending_sha256=SNAP,rows=outrows,production_changed=False,
        global_representative_certified=False,applied_to_experimental_registry=False,original_archive_replayed=True,
        held={"лаборатория":"Distinct figurative domain apart from facility/organization.", "рецессия":"Economics and dentistry distinct; no frequency transfer.","конверсия":"Multiple specialist senses not isolated by noun POS."})
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in outrows])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("base","native","blockers","models","cfg","approved","original","out"):p.add_argument("--"+a,type=Path,required=True)
    run(**vars(p.parse_args()))
