"""Reproduce the fourth development cohort supported by publisher and Latin evidence."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="030da2f99ceda261132974e1a5f975e814a553d5"
BLOCKERS="12fb6154b8883a19d86383c7e40a4dfd75199b0de53ee1c0da5c77d477925f6e"
NATIVE={"en":"4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",
        "es":"b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427",
        "fr":"224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",
        "it":"edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63"}
CASES={
 "3362":("fr","cur","pédicure","noun",256490,0,"chiropodist, podiatrist","7acbc39339e601899ffec2d9750ebd91f03c220894e83e0c8487533f2848992b",
   "n35756",("n11978",),"compound:pedi-cure","pédi-:lexical_compound","https://www.cnrtl.fr/etymologie/p%C3%A9dicure",
   "TLFi records the professional noun in 1781 and identifies the French compound pédi- + -cure. The archived root cur is attested through the second element (Latin cura), not through the foot component, which is the lookup locator only."),
 "1721":("en","alter","altercation","noun",19690,0,"An angry or heated dispute.","59c6fc5ee79014eac62275d353ce3048f76cda4990c62648559357efd0dcb211",
   "n2017",("n2020",),"latin-pivot:altercor","altercor_denominal_dispute_verb","https://www.merriam-webster.com/dictionary/altercation",
   "The modern noun denotes a heated verbal dispute. Latin altercatio documents the same sense and the earlier verb altercor from alter. The first formation is the dispute verb, not the later action noun or alternus."),
 "1368":("it","fac","magnifico","adj",1879,0,"magnificent","46cef277ba99e7f8deba6db36293b2d874313b71234b25e4235fb7792617a80b",
   "n27637",(),"latin-pivot:magnificus","magni-:lexical_compound","https://www.treccani.it/vocabolario/magnifico/",
   "Treccani explicitly distinguishes the adjective and documents Latin magnus + the stem of facere. This is the already bound magnificus first compound, not the distinct first-person form of magnificare."),
 "6742":("es","lumin","luminaria","noun",130268,0,"luminary, star, celebrity","310380d2feb2215f05a4985147c93a389bc6984c03adb8394c7dcf7e3dd29083",
   "n27193",("n27194",),"latin-pivot:luminare","luminare_light_giver_noun","https://dle.rae.es/luminaria",
   "The RAE records the figurative person reading and the plural donor luminaria. Lewis–Short explicitly derives luminare from lumen and documents both the light-giver and celestial readings. The archived person reading uses the same noun; the lamp reading is not separately bound here."),
 "9992":("es","reg","rector","adj",4991,0,"governing, directing","d9071517154c27e85a4c31e02cd8be14ea45f4834f850bb8f9c9650e66f31c96",
   "n40664",("n40913",),"latin-pivot:rector","rector_deverbal_agent_noun","https://dle.rae.es/rector",
   "The RAE marks the governing reading as an adjective from Latin rector. The Latin formative is the actor noun on rego; the modern university title is not the selected scope."),
 "1308":("es","fac","satisfacer","verb",4008,0,"to satisfy, fulfil / fulfill","e2b0e26cfafd3cc58b4fbe47cdcae85407150e4adbe24a84b88cc06a83a979f5",
   "n42711",("n42705",),"latin-pivot:satisfacio","satis-:lexical_compound","https://dle.rae.es/satisfacer",
   "The RAE records the fulfil reading and Latin satisfacere; the Latin entry directs to the construction with satis. Bind the lexical satis + facere formation, rather than a productive Spanish prefix."),
 "12530":("es","vert","aniversario","adj",127773,0,"annual; yearly","4bd017687893d71c0765dda995ebe002a842598b785d88e451544e18c3c38a71",
   "n2666",("n50654",),"latin-pivot:anniversarius","anni-:lexical_compound","https://dle.rae.es/aniversario",
   "The RAE confirms the rare adjectival annual reading, distinct from the frequent noun. Lewis–Short identifies annus plus verto in anniversarius; per the archive use the annual-return compound, not a local adjectival suffix."),
 "8322":("fr","numer","numérique","adj",87402,0,"number, numeric, numerical","b98629ef691293afeeca576132955cbbc8cd6840591b85013023796787f9996a",
   "n31419",(),"native-suffix:relational:-ique","-ique","https://www.cnrtl.fr/etymologie/num%C3%A9rique",
   "TLFi attests the number-related adjective in 1616 and explicitly gives learned formation from Latin numerus with French -ique. This scope does not bind the modern digital noun."),
}
LATIN={
 "n2020":("altercor",b"<etym>alter</etym>"),
 "n2666":("annĭversārĭus",b"<etym>annusverto</etym>"),
 "n27194":("lūmĭnāre",b"<etym>lumen</etym>"),
 "n27637":("magnĭfĭcus",b"[magnus-facio]"),
 "n40664":("rector",b"<etym>rego</etym>"),
 "n42711":("sătisfăcĭo",b"v. satis, II. D."),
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
        withheld={"9673":"Pureza: suffixation within Spanish and continuation of Latin puritia both remain documentary possibilities.",
                  "5764":"Jury-member jurado: RAE gives Spanish participial origin, native supplement gives direct descent from Latin juratus; exact first nominal stage not bound.",
                  "466":"Constructed-script noun must not be assigned to the Latin conscriptus locus; check modern independent sources for the exact coinage."})
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","en","es","fr","it","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
