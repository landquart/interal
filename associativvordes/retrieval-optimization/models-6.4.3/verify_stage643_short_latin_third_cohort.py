"""Reproduce the third development cohort supported by publisher and Latin evidence."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="61b39505df61147c9a6de7a124706d81a9b48dd0"
BLOCKERS="2f690ae00387d8555b0465f9b690d7273636dfabad8e8e1693d2f32d99caa059"
NATIVE={"en":"4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427",
        "fr":"224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",
        "it":"edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63"}
CASES={
 "12299":("en","vac","vacuity","noun",147859,0,"Emptiness.","ce3af4e4d2cc3d43a52be6e3487d10bb598535ff7c22a36e29f53087546e4fa3",
   "n50068",("n50071","n50065"),"latin-pivot:vacuus","-uus","https://www.ahdictionary.com/word/search.html?q=vacuity",
   "Vacuity continues the ordinary emptiness noun vacuitas from vacuus, explicitly derived from vacare. The earlier adjective is the existing first model."),
 "1091":("en","fac","beatific","adj",23154,0,"Blessed, blissful, heavenly.","0e08b86e1aa7d72777b2b48a02e1b2697de60766dfd10836e206cf3b39f0b3a3",
   "n5083",("n5082","n5088"),"latin-pivot:beatificus","beati-:lexical_compound","https://www.ahdictionary.com/word/search.html?q=beatific",
   "Latin beatus plus the making formative -ficus supplies the original compound. Distinct from the vivus or aedes compounds and from an appearance-only reading."),
 "856":("fr","sent","sensoriel","adj",246861,0,"sensory, sensorial","a4c5dad324358493bdf6b8acdd93f6b9e5208bea50d76f75918620bbc5a67493",
   "n43660",("n43664",),"latin-pivot:sensus","sensus_deverbal_perception_noun","https://www.dictionnaire-academie.fr/article/A9S1239",
   "Académie identifies sensorium and TLFi derives that word from the sense noun sensus on sentire. The French adjectival ending is later."),
 "7483":("es","mir","admirador","adj",129397,0,"admiring","acdf887d9b3b8ab06a9e86a90e5a5e809310a3f175b099bf728f70772429a200",
   "n888",("n889",),"prefix:direction:ad","ad-","https://dle.rae.es/admirador",
   "The adjective expressing admiration continues the ad-miror branch through admirator. Neither the admirer noun nor a bare agent suffix alone supplies the model."),
 "12845":("es","volu","volumen","noun",10834,1,"volume (a bound book)","922e80ff74a77e2f0fe032edbcdb4dd93873fbfd324b364b5248d15846554cb6",
   "n51331",("n51363",),"latin-pivot:volumen","-men:deverbal_result_noun","https://dle.rae.es/volumen",
   "The RAE explicitly attests the Latin book/scroll donor; Latin volumen is formed on volvere. Sound and cubic capacity are not used."),
 "10449":("it","sec","insetto","noun",20666,0,"insect, bug","c62f56ad5c19b0abe456e42a2755461c5816c6ad466f80d5873e4d95c9010651",
   "n23772",("n23770","n23761"),"prefix:direction:in","in-","https://www.treccani.it/vocabolario/insetto_res-378be87e-0021-11de-9d89-0016357eee51/",
   "The exact zoological noun continues Latin insectum, from the participle of in-secare; nominal use follows the directional cutting verb, not a homographic branch."),
}
LATIN={
 "n50071":("văcŭus",b"<etym>vaco</etym>"),"n5082":("bĕātĭfĭco",b"<etym>beatus-facio</etym>"),
 "n43664":("sensus",b"<etym>sentio</etym>"),"n51331":("vŏlūmen",b"volvo; a thing that is rolled"),
}

def run(base,blockers,routes,source,en,es,fr,it,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:raise ValueError("locked archive or Latin changed")
    w=Path(__file__).parent
    blocked=set()
    for file in EXCLUSIONS:
        with gzip.open(w/file,"rt",encoding="utf-8") as s:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,s))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={i:r["old_model"] for r in read_gz(blockers,BLOCKERS) for i in r["scopes_awaiting_current_formative_proof"] if i in targets}
    routes={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in targets}
    by_l={}
    for l,path in (("en",en),("es",es),("fr",fr),("it",it)):
        if digest(path)!=NATIVE[l]:raise ValueError("native dictionary changed")
        lines={q[4] for q in CASES.values() if q[0]==l}
        with gzip.open(path,"rb") as s:
            found={}
            for i,b in enumerate(s,1):
                if i in lines:found[i]=b
                if len(found)==len(lines):break
        by_l[l]=found
    want={node for q in CASES.values() for node in (q[8],*q[9])}
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in want}
    for node,(head,etym) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or etym not in b:raise ValueError("documentary anchor drift")
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for id,q in sorted(CASES.items()):
            la,fa,word,pos,line,slot,gloss,d,head,older,suffix,component,url,why=q
            i=f"et11:membership:{id}";f=f"et11:family:{fa}";g=routes[i]
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"])!=("unique_documentary_head",la,f,pools[i])
                or (la,word.casefold()) in blocked):raise ValueError("not unique non-excluded development route")
            entry,=g["heads"]
            if (entry["entry"],entry["entry_sha256"])!=(head,sha256(latin[head]).hexdigest()):
                raise ValueError("route head changed")
            row=by_l[la][line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,la,pos) or gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):raise ValueError("exact recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,la,word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language=la,word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{fa}:{la}:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,Latin_edition=LS_URL,Latin_sha256=LS_PIN,entry=entry,
                earlier=[dict(node=n,head=H.search(latin[n])[1].decode(),hash=sha256(latin[n]).hexdigest()) for n in older],
                native_edition_sha256=NATIVE[la],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False,
        withheld={"3544":"Exact English tooth-material reading is clear, but early French versus English dentine/dentin route needs stronger documentary control.",
                  "8384":"Treccani derives nutritivo within Italian from nutrire, whereas the supplemental native source cites Late Latin nutritivus; first historical route not bound."})
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","en","es","fr","it","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
