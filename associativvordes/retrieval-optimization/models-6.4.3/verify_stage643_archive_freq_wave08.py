"""Reproduce the two exact archived-development frequency floors (no sense allocation)."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv,gzip,json,math,re,sqlite3
from inventory_model_frequency_scopes import digest
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm,read_rows,approved_values
from review_frequency_model_frontier import recalc
from integrate_stage643_development_ledger import cap_from_base
from verify_stage643_lexique_wave07 import BASE,SOURCE,PINS,SID

BLOCK="fdf0b65a558cd83e9f6c57edbbfa06cd231ea3fbd1735ced6fe5f95b456726fc"
REG="0b2043d8624dc6ca39d702dc599310f6055ec13a8733f7e38b9b95af79433966"
CFG="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"
RU=("86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e",443260)
POS={"507":("fr","manuscrit","adj"),"10951":("ru","соната","noun")}
PUB={"507":"https://www.cnrtl.fr/definition/manuscrit/adjectif","10951":"https://lexicography.online/explanatory/kuznetsov/%D1%81/%D1%81%D0%BE%D0%BD%D0%B0%D1%82%D0%B0"}
H={"supplement":(93986,"2f6e3539a629822b413381d096cf3b6123fa1fffd7b36962e1ab16040b648460"),"native":(299223,"5fd2be5c448f47999b6a2eb7c77b025815fc5a63b3935a93ed8990edc3d9e988"),"ru":(28754,"da01fd952bd8bb144ceb472921d8e672b33c1212ffadf99d987725111da2f796")}

def one_head(p,which,lang,word,pos):
    pin,n=RU if which=="ru" else PINS[which]
    if digest(p)!=pin:raise ValueError("dictionary edition drift")
    rx=re.compile(rb'"word"\s*:\s*"'+word.encode()+rb'"',re.I)
    out=[]
    with gzip.open(p,"rb") as f:
        for i,b in enumerate(f,1):
            if not rx.search(b):continue
            r=json.loads(b)
            if (r.get("lang_code"),r.get("word","").casefold())!=(lang,word) or r.get("pos") not in {pos,"name"}:continue
            slots=[(j,s["glosses"]) for j,s in enumerate(r["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if slots:out.append(dict(line=i,spelling=r["word"],pos=r["pos"],slots=slots,raw_sha256=sha256(b).hexdigest(),edition_sha256=pin,edition=which))
    if i!=n:raise ValueError("dictionary traversal incomplete")
    r,=out
    if (r["line"],r["raw_sha256"])!=H[which] or (r["spelling"],r["pos"])!=(word,pos) or len(r["slots"])!=1:raise ValueError("exact lexical head not uniquely attested")
    return r

def pinned_gz(p,pin):
    z=gzip.decompress(p.read_bytes())
    if sha256(z).hexdigest()!=pin:raise ValueError("replay lock drift")
    return list(map(json.loads,z.splitlines()))

def run(base,replay,supplement,native,russian,original,cfg,approved,out):
    lx=original/"Lexique383.tsv"
    if (digest(base),digest(lx),digest(cfg))!=(BASE,SOURCE,CFG):raise ValueError("base, Lexique or source catalogue drift")
    groups=pinned_gz(replay/"archived-group-blockers.jsonl.gz",BLOCK);registry=pinned_gz(replay/"working-model-registry.jsonl.gz",REG)
    exact={g["scopes_awaiting_typed_frequency_proof"][0]:g for g in groups if g["first_actual_blocker"]=="original_lexeme_frequency_unresolved" and len(g["scopes_awaiting_typed_frequency_proof"])==1}
    settings={x["id"]:x for x in json.loads(cfg.read_bytes())["sources"]}
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i,(l,w,p) in POS.items():
            s="et11:membership:"+i; g=exact[s]; m,=g["model_keys"]; record,=[q for q in registry if q["model"]==m]
            x=record["conditional_representative"]
            if record["working_representative"] or x["scope"]!=s or x["F"] is not None:raise ValueError("unexpected nomination")
            data,=db.execute("select payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language=? and word=? and family=? and lexeme_id=? and sense_id=?",(s,l,w,g["family"],x["lexeme"],x["sense"])).fetchone()
            gloss=json.loads(data)["gloss"]
            data,=db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(l,w)).fetchone()
            q=json.loads(data); hi=cap_from_base(q)
            if l=="fr":
                heads=[one_head(z,key,l,w,p) for z,key in [(supplement,"supplement"),(native,"native")]]
                if gloss not in heads[1]["slots"][0][1]:raise ValueError("archival gloss not the exact native adjective")
                with lx.open(encoding="utf-8",newline="") as f:
                    loci=[(j,t["cgram"],t["freqlemlivres"]) for j,t in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2) if t["lemme"]==t["ortho"]==w and t["islem"]=="1"]
                if loci!=[(80059,"ADJ","2.64"),(80060,"NOM","17.36")]:raise ValueError("Lexique POS preimage drift")
                norm=q["categories"]["normative"]; corpus,=[a for a in q["observations"] if a["source"]==SID];hit,=corpus["hits"]
                if (hit["match"],hit["spelling"],norm["sourceIds"])!=("exact",w,[SID]) or Decimal(str(hit["ipm"]))!=sum(Decimal(z[2]) for z in loci) or not math.isclose(norm["weight"],1/3):raise ValueError("Lexique accepted spelling drift")
                ipm=Decimal(loci[0][2]); F=[norm["weight"]*min(100,100*math.log1p(float(ipm))/math.log(301)),hi]
                details=dict(source=SID,source_sha256=SOURCE,typed_corpus_ipm=str(ipm),original_loci=loci[:1],excluded_noun_loci=loci[1:],lexical_head_review=heads)
            else:
                h=one_head(russian,"ru",l,w,p)
                if h["slots"]!=[(0,["sonata"])] or gloss!="инструментальная соната":raise ValueError("archived sonata sense drift")
                proofs={}; obs=[]
                for name,c in SOURCES.items():
                    sid="ru/"+c["approved"]; k=original/(c["stem"]+".tsv.xz"); ap=approved/sid
                    if (digest(k),digest(ap))!=(c["sha256"],settings[sid]["sha256"]):raise ValueError("RU original/approved source drift")
                    loc,n=read_rows(k,{w}); ((line,tag,count),)=loc[w]
                    if n!={"rnc":55425,"ruwac":493246}[name] or tag!=c["tags"]["noun"]:raise ValueError("RU POS tag/census drift")
                    rank,ipm=approved_values(ap)[w]
                    if ipm!=rounded_ipm(count,c["denominator"]):raise ValueError("RU typed sum mismatch")
                    proofs[sid]=dict(source=sid,exact_IPM=str(ipm),source_sha256=c["sha256"],POS_tag=tag,original_loci=[[line,tag,count]],denominator=c["denominator"],rank=rank)
                for v in q["observations"]:
                    sid=v["source"]; lo=0; upper=None if any(z["match"]!="exact" for z in v["hits"]) else v["upper_IPM"]
                    if sid in proofs:
                        hit,=v["hits"];z=proofs[sid]
                        if (hit["match"],hit["spelling"],hit["rank"],Decimal(str(hit["ipm"])))!=("exact",w,z["rank"],Decimal(z["exact_IPM"])):raise ValueError("RU approved spelling drift")
                        lo=float(z["exact_IPM"])
                    obs.append(dict(source=sid,ipm=[lo,upper]))
                F,_=recalc(obs,settings)
                details=dict(typed_corpus_counts=list(proofs.values()),spelling_frequency_observations=obs,lexical_head=h)
            if not 0<F[0]<=F[1]<=hi+1e-8:raise ValueError("invalid bounded score")
            rows.append(dict(scope=s,family=g["family"],language=l,word=w,lexeme=x["lexeme"],sense=x["sense"],model=m,first_component=x["first_component"],F=F,publisher=PUB[i],frequency_is_lemma_not_specific_sense=True,working_only=True,**details))
    packet=dict(frozen_archived_blocker_sha256=BLOCK,frozen_registry_sha256=REG,source_lock_sha256=CFG,rows=rows,production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False,original_archive_replayed=True)
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["scope"],a["word"],a["F"]) for a in rows])

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("base","replay","supplement","native","russian","original","cfg","approved","out"):p.add_argument("--"+a,type=Path,required=True)
    run(**vars(p.parse_args()))
