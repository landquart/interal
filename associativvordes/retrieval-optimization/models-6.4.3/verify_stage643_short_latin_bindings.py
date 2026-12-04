"""Verify reviewed exact development readings from the first short Latin cohort."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL
from inventory_model_frequency_scopes import digest

BLOCKER_PIN="2d95506398fb5edbf95fef69b1c9cfaef83ea06cb9541c68825b7c8ef5c9c550"
ROUTE_PIN="865ec85bee0efc07a63848fc0ff29e1e87ddf67176fb6bccf35590b16595eac1"
DB_PIN="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
NATIVE_PINS={
 "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427",
 "fr":"224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
}
CASES={
 "4380":dict(lang="es",family="flu",word="confluencia",pos="noun",gloss="confluence",line=225486,slot=0,
   raw="f7ed9255df9fa1b1ad6653abf4e2890be7b5b6e74ce2c652e291f63cffc549c8",head="n10174",
   chain=("n10176","con-flŭo","2bd671eb665b7fed6873d7f11262430627a21316b11db05416aa6e126769fb76"),
   suffix="prefix:together:con",component="con-",urls=["https://dle.rae.es/confluencia","https://dle.rae.es/confluir"],
   why="The exact ordinary noun continues confluentia, formed on con-fluo; the action noun comes after the cumulative prefix. The Argentine name and the innovative narrower grammatical label are not used."),
 "5688":dict(lang="fr",family="judic",word="adjudication",pos="noun",gloss="adjudication",line=14293,slot=1,
   raw="ed611cf395a5d6e61522ffb2e7eaaf744000cbbb53b4badc15e928d8e9b2be64",head="n839",
   chain=("n840","ad-jūdĭco","7c7e80fce16ed055588db29e862853a5876b9559abaef3a73e38da3daf690c15"),
   suffix="prefix:direction:ad",component="ad-",urls=["https://www.cnrtl.fr/etymologie/adjudication","https://www.cnrtl.fr/definition/adjuger"],
   why="TLFi's award-by-judgment noun continues Latin adiudicatio on ad-iudico; the legal allocation prefix comes before the noun suffix."),
 "12647":dict(lang="es",family="viv",word="vivíparo",pos="adj",gloss="viviparous",line=309599,slot=0,
   raw="0eaf3be1757b981b453f2640895971ad6226278cfa28d5ee30dfa6207cf076d6",head="n51235",
   chain=None,compound="vivus-pario",suffix="latin-pivot:viviparus",component="pario:lexical_compound",
   urls=["https://dle.rae.es/viv%C3%ADparo"],
   why="The RAE adjective continues the classical vivus-plus-pario compound; the productive lexeme is distinct from any later substantivization."),
}

def read_gz(path,pin):
    b=gzip.decompress(path.read_bytes())
    if sha256(b).hexdigest()!=pin:raise ValueError("working input changed")
    return map(json.loads,b.splitlines())
def run(base,blockers,routes,source,es,fr,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:raise ValueError("locked archive or Latin changed")
    w=Path(__file__).parent
    blocked=set()
    for file in ("owner-exact-model-decisions-20261203-exclusions.jsonl.gz","owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz"):
        with gzip.open(w/file,"rt",encoding="utf-8") as s:
            for r in map(json.loads,s):blocked.add((r["language"],r["word"].casefold()))
    want={f"et11:membership:{k}" for k in CASES}
    ng={i:r["old_model"] for r in read_gz(blockers,BLOCKER_PIN) for i in r["scopes_awaiting_current_formative_proof"] if i in want}
    routes={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in want}
    by_l={}
    for l,path in (("es",es),("fr",fr)):
        if digest(path)!=NATIVE_PINS[l]:raise ValueError("native dictionary changed")
        lines={q["line"] for q in CASES.values() if q["lang"]==l}
        with gzip.open(path,"rb") as s:by_l[l]={i:b for i,b in enumerate(s,1) if i in lines}
    want_entries={q["head"] for q in CASES.values()}|{q["chain"][0] for q in CASES.values() if q["chain"]}
    entries={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in want_entries}
    r=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i0,c in sorted(CASES.items()):
            i=f"et11:membership:{i0}"; g=routes[i]; la=c["lang"];word=c["word"];fam="et11:family:"+c["family"]
            if g["lookup_status"]!="unique_documentary_head" or (g["language"],g["family"],g["archival_model"])!=(la,fam,ng[i]) or (la,word.casefold()) in blocked:
                raise ValueError("not unique non-excluded development route")
            h,=g["heads"]
            if (h["entry"],sha256(entries[c["head"]]).hexdigest())!=(c["head"],h["entry_sha256"]):raise ValueError("Latin node drift")
            older=[]
            if c["chain"]:
                node,head_,pin=c["chain"]; old=entries[node]
                if H.search(old)[1].decode()!=head_ or sha256(old).hexdigest()!=pin:raise ValueError("older segmented donor drift")
                older.append(dict(node=node,head=head_,hash=pin))
            elif h["introductory_etymology"]!=c["compound"]:raise ValueError("classical compound drift")
            nat=by_l[la][c["line"]]; n=json.loads(nat); s=n["senses"][c["slot"]]
            if ((n["word"],n["lang_code"],n["pos"])!=(word,la,c["pos"])
                or sha256(nat).hexdigest()!=c["raw"] or c["gloss"] not in s["glosses"] or s.get("form_of") or s.get("alt_of")):
                raise ValueError("recipient sense or exact slot drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(fam,la,word) or a[5]=="base" or a[6:8]!=(ng[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            old=json.loads(a[8])
            if old["source_status"]!="confirmed" or old["gloss"]!=c["gloss"]:raise ValueError("archival gloss drift")
            r.append(dict(scope=i,family=fam,language=la,word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=old["gloss"],
                documented_model=f"stage643:model:{c['family']}:{la}:{c['suffix']}",documented_first_component=c["component"],
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=c["urls"],Latin_edition=LS_URL,Latin_sha256=LS_PIN,entry=h,earlier=older,
                    native_edition_sha256=NATIVE_PINS[la],line=c["line"],slot=c["slot"],raw_sha256=c["raw"]),
                decision_reason=c["why"]))
    receipt=dict(head="6ebc761dfc6ed16e98aa336ec96557730f8b7cd3",archival_blocker_input_sha256=BLOCKER_PIN,
        route_batch_sha256=ROUTE_PIN,bindings=len(r),records=r,production_changed=False,global_representative_certified=False,
        membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False,
        withheld={"3221":"TLFi explains French formation from croissance; lower dictionary and candidate route cite Latin dēcrescentia; first formative diverges.",
                  "10402":"The archived English verb is not the well-supported noun head; verb first derivation and same-meaning external control remain open."})
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(r))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","es","fr","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
