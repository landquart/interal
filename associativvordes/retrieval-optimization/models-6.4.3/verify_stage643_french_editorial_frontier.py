"""Rebind exact current-blocker French development readings to reviewed original dictionaries."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="7611080b6fab777279ef50d2a0cf7c06d3723864"
BLOCKERS="dba2dd12c1ed5270b598348831141f0e6763fb44c6d123c920c1e0a5f9e04a2a"
ROUTES="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
FR="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
ACA="https://www.dictionnaire-academie.fr/article/"
TLFI="https://www.cnrtl.fr/etymologie/"
USITO="https://usito.usherbrooke.ca/d%C3%A9finitions/"
LATIN={
 "n13337":("dē-scrībo",b"To copy off"),
 "n13338":("dēscriptĭo",b"<etym>describo</etym>"),
 "n31419":("nŭmĕrus",b"a number"),
 "n42012":("rumpo",b"root rup"),
 "n42036":("ruptūra",b"a fracture"),
}
NATIVE_GLOSS={
 "514":"description",
 "8327":"numerology",
 "10081":"breakup, rupture",
}
CASES={
 "514":("description","scrib","noun",2968,"2865b01308fb02dd7cb2a5a4aa7cfd9fda55fb136c9a70910c12bea9677c7e1a","Action de décrire, développement par lequel on décrit, on dépeint ; résultat de cette action.","prefix:away:de","de-","n13337",[TLFI+"description","https://www.cnrtl.fr/definition/description"],"The sole native English gloss description is bound to the exact French archival action/result of describing, explicitly documented by TLFi. It is not the legal inventory sense. The earlier Latin compound describere precedes the nominal descriptio."),
 "8327":("numérologie","numer","noun",255535,"d7247da9936288a9ca782b043a3a43088e1accb2b7aca1f533e29d5107e126b0","Ensemble de croyances et de pratiques fondées sur l’attribution de propriétés à des nombres.","native-compound:logie","-logie:lexical_compound","n31419",[ACA+"A9N0821",USITO+"num%C3%A9rologie"],"The sole native gloss numerology corresponds to the exact belief/practice of attributing properties to numbers as documented by the Academy and Usito. The Academy explicitly analyses the compound as numerus and logos, with no inherited counting-verb pivot."),
 "10081":("rupture","rup","noun",9694,"9c44f19eea858fab78cc42fe54752afa966cf2840c373d344618f5387188dc19","разрыв","latin-pivot:ruptura","-ura","n42036",[TLFI+"rupture","https://www.cnrtl.fr/definition/rupture"],"The sole native breakup/rupture reading matches archival Russian разрыв in its break/separation sense. TLFi attests those readings in the French noun and links it to Latin ruptura; the pin attests the Latin fracture noun and its morphological family rumpere (ruptum). Do not use this as a bridge to other specialised senses."),
}

def run(base,blockers,routes,source,fr,out):
    if (digest(base),digest(source),digest(fr))!=(DB_PIN,LS_PIN,FR):
        raise ValueError("fixed evidence editions changed")
    targets={f"et11:membership:{k}" for k in CASES}
    w=routes.parent
    blocked=set()
    for name in EXCLUSIONS:
        with gzip.open(w/name,"rt",encoding="utf-8") as f:
            blocked.update((a["language"],a["word"].casefold()) for a in map(json.loads,f))
    for name in ("stage643-french-editorial-models-01.json","stage643-french-editorial-models-02.json","stage643-french-editorial-models-03.json"):
        if targets & {r["scope"] for r in json.loads((w/name).read_bytes())["records"]}:
            raise ValueError("already documented scope")
    pools={}
    for b in read_gz(blockers,BLOCKERS):
        p=b["scopes_awaiting_current_formative_proof"]
        if len(p)!=1:continue
        if b["first_actual_blocker"]=="earliest_model_documentation_needed":
            pools.update({i:b["old_model"] for i in p if i in targets})
    rts={t["scope"]:(r,t) for r in read_gz(routes,ROUTES) if not r["contains_uninspected_non_development_scope"]
         for t in r["pending_development_readings"] if t["scope"] in targets}
    if set(pools)!=targets or set(rts)!=targets:raise ValueError("scope no longer best eligible development work")
    numbers={q[3] for q in CASES.values()}
    native={}
    with gzip.open(fr,"rb") as f:
        for i,b in enumerate(f,1):
            if i in numbers:native[i]=b
            if len(native)==len(numbers):break
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,(head,needle) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or needle not in b:raise ValueError("Latin documentary anchor changed: "+node)
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for ident,q in sorted(CASES.items(),key=lambda x:int(x[0])):
            word,short,pos,line,h,gloss,key,comp,node,urls,why=q
            family=f"et11:family:{short}"; i=f"et11:membership:{ident}"; g,t=rts[i]
            exact=[FR,line,h,0]
            if ((g["language"],g["family"],g["archival_group"],t["word"],t["archival_POS"])!=("fr",family,pools[i],word,pos)
                or t["exact_literal_slots"] or t["native_article_pointers"]!=[[[FR,line,h],[0]]] or ("fr",word.casefold()) in blocked):
                raise ValueError("not a pending exact non-excluded French route")
            raw=native[line];n=json.loads(raw);s=n["senses"][0]
            if sha256(raw).hexdigest()!=h or (n["word"],n["lang_code"],n["pos"])!=(word,"fr",pos) or s.get("glosses")!=[NATIVE_GLOSS[ident]] or s.get("form_of") or s.get("alt_of"):
                raise ValueError("recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(family,"fr",word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:raise ValueError("archive sense drift")
            source_rec=dict(publisher=urls[0],editorial_witnesses=urls,historical_search_locators=t["explicit_donor_lookup_hints"],
                native_edition_sha256=FR,line=line,slot=0,raw_sha256=h,
                exact_manually_reviewed_publisher_bridge=dict(archive_gloss=gloss,native_gloss=NATIVE_GLOSS[ident],publisher_defines_corresponding_sense=True))
            if node: source_rec.update(Latin_edition=LS_URL,Latin_sha256=LS_PIN,earlier=dict(node=node,head=LATIN[node][0],hash=sha256(latin[node]).hexdigest()))
            output.append(dict(scope=i,family=family,language="fr",word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{short}:fr:{key}",documented_first_component=comp,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,source=source_rec,decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTES,bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","source","fr","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
