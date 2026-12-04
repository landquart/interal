"""Reproduce the exact recipient scopes from publisher-reviewed English route candidates."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from verify_stage643_short_latin_bindings import ROUTE_PIN,DB_PIN,LS_PIN,read_gz
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="18be5ec8b6e82ef3373a5e3e05b86b6c4bb0a2ba"
BLOCKERS="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
MED_PIN="dd3adf622ec4da64cf5fcfd282e971c13ddb1a982c11a48a38527363ba466d74"
NATIVE={"en":"4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"}
LATIN={
 "n31972":("ob-tĭnĕo",b"possess"),
 "n42431":("salvātĭo",b"salvation"),
 "n42441":("salvo",b"<etym>salvus</etym>"),
 "n43092":("scrībo",b"write"),
 "n14429":("dis-solvo",b"loosen asunder"),
 "n13397":("dē-sōlo",b"to leave alone"),
 "n34541":("penso",b"<etym>pendo</etym>"),
}
CASES={
 "11761":("ten","obtain","verb",25060,0,"To get hold of; to gain possession of, to procure; to acquire, in any way.","6cafa871df2f0e09e3e93bbaba7d4730c7b62401721f7a94f49dfad38282073c",
  ("enm","obteinen","MED30131"),("n31972",),"prefix:retention:ob","ob-","https://www.merriam-webster.com/dictionary/obtain",
  "The exact acquiring verb continues Middle English obteinen and Latin obtinere, either mediated by Anglo-French or reinforced by Latin. Both routes share the ob- bound branch on tenere. The contact route therefore does not change the first formative."),
 "10181":("salv","salvation","noun",46747,0,"The process of being saved, the state of having been saved (from hell).","c7431a9b46357ae048595f104139c0d66d8dfbeb3cc2155e1effcda8c8d60cf3",
  ("enm","savacioun","MED38630"),("n42441","n42431"),"latin-pivot:salvo","salvare_deadjectival_verb","https://www.merriam-webster.com/dictionary/salvation",
  "The exact religious deliverance noun comes through Anglo-French to Middle English; the first lexical branch is Latin salvare from salvus. Lewis–Short explicitly associates the late-Latin noun with Vulgate deliverance and attests the earlier deadjectival verb."),
 "475":("scrib","scribble","verb",35903,0,"To write or draw carelessly and in a hurry.","ba1b79893ff9f777f95cb69785bfd014fbac4556256b6145671ed2d89c370c71",
  ("enm","scriblen","MED39037"),("n43092",),"medieval-latin-pivot:scribillare","scribillare_derivative_of_scribere","https://www.merriam-webster.com/dictionary/scribble",
  "For the exact hurried-writing verb, Merriam-Webster separates the Medieval Latin scribillare derivative on scribere from the unrelated historical scribble about wool carding. The Middle English scriblen locator and pinned native exact reading anchor that route."),
 "10821":("solu","dissolve","verb",46060,4,"To disintegrate chemically into a solution by immersion into a liquid or other material.","59091d095e3d1eaae7f497b167fccb26e023b9507f0d0d35f3e4a416fd714187",
  ("enm","dissolven","MED12110"),("n14429",),"prefix:separation:dis","dis-","https://www.merriam-webster.com/dictionary/dissolve",
  "Merriam-Webster records both the solution-making verb and Latin dis- + solvere. The chemical sense is not an independent lexical homonym of the earlier loosening verb. Reuse dis-, not the senses of solvent noun."),
 "10768":("sol","desolate","adj",52855,0,"Deserted and devoid of inhabitants.","83246fb4cd04f87ca67e8d7e8b857b1e3d01c1242566f42c055b9e46fa2e99f8",
  ("enm","desolat","MED11332"),("n13397",),"prefix:away:de","de-","https://www.merriam-webster.com/dictionary/desolate",
  "The deserted-place adjective continues Middle English desolat and Latin desolatus. Lewis–Short records the earlier dē-sōlō verb and Merriam-Webster analyzes de- away plus solus. The later participle is not the first lexical formative."),
 "8817":("pend","pensive","adj",31002,0,"Engaged in, involving, or reflecting deep or serious thought.","4ddba1ec8350ab5843572943dd289f113645cf3c752f66cf8f62241374fd88db",
  ("enm","pensif","MED32862"),("n34541",),"latin-pivot:penso","penso_iterative_verb","https://www.merriam-webster.com/dictionary/pensive",
  "Merriam-Webster documents the Old French -if adjective through penser from Latin pensare, explicitly the iterative of pendere. Lewis–Short classifies Latin penso as a frequentative on pendo. That first formation predates French -if."),
}

def run(base,blockers,routes,med,source,en,out):
    if digest(base)!=DB_PIN or digest(source)!=LS_PIN:
        raise ValueError("archive or Latin source changed")
    blocked=set()
    for filename in EXCLUSIONS:
        with gzip.open(routes.with_name(filename),"rt",encoding="utf-8") as fh:
            blocked.update((q["language"],q["word"].casefold()) for q in map(json.loads,fh))
    targets={f"et11:membership:{k}" for k in CASES}
    pools={}
    for r in read_gz(blockers,BLOCKERS):
        pending=r["scopes_awaiting_current_formative_proof"]
        if r["first_actual_blocker"]=="earliest_model_documentation_needed" and len(pending)==1 and pending[0] in targets:
            pools[pending[0]]=r["old_model"]
    rts={i:r for r in read_gz(routes,ROUTE_PIN) for i in r["scopes"] if i in targets}
    mids={r["scope"]:r for r in read_gz(med,MED_PIN) if r["scope"] in targets}
    if digest(en)!=NATIVE["en"]:
        raise ValueError("recipient edition changed")
    need={q[3] for q in CASES.values()}
    found={}
    with gzip.open(en,"rb") as f:
        for i,b in enumerate(f,1):
            if i in need:found[i]=b
            if len(found)==len(need):break
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in LATIN}
    for node,(head,needle) in LATIN.items():
        b=latin[node]
        if H.search(b)[1].decode()!=head or needle not in b:
            raise ValueError("Latin documentary anchor changed: "+node)
    output=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for ident,q in sorted(CASES.items()):
            fa,word,pos,line,slot,gloss,d,donor,ancestors,suffix,component,url,why=q
            i=f"et11:membership:{ident}";f=f"et11:family:{fa}";g=rts[i]
            expected_lane="not_latin_source" if donor[0]=="enm" else "unique_documentary_head"
            if ((g["lookup_status"],g["language"],g["family"],g["archival_model"],g["route"])!=(expected_lane,"en",f,pools[i],list(donor[:2]))
                or ("en",word.casefold()) in blocked):
                raise ValueError("not a pending exact non-excluded English route")
            entry=None
            if donor[0]=="enm":
                md=mids[i];entry,=md["entries"]
                if (md["old_model"],md["lookup_status"],md["donor"],entry["entry"],entry["flags"],entry["pos"])!=(pools[i],"unique_clean_head_locator",donor[1],donor[2],[],[{"adj":"adjective","noun":"noun","verb":"verb"}[pos]]):
                    raise ValueError("MED locator changed")
            row=found[line]; n=json.loads(row);s=n["senses"][slot]
            if (sha256(row).hexdigest()!=d or (n["word"],n["lang_code"],n["pos"])!=(word,"en",pos) or gloss not in s["glosses"]
                or s.get("form_of") or s.get("alt_of")):
                raise ValueError("recipient drift")
            a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not a or a[:3]!=(f,"en",word) or a[5]=="base" or a[6:8]!=(pools[i],"derivative_working_only"):
                raise ValueError("archive status drift")
            af=json.loads(a[8])
            if af["source_status"]!="confirmed" or af["gloss"]!=gloss:
                raise ValueError("archive sense drift")
            output.append(dict(scope=i,family=f,language="en",word=word,lexeme=a[3],sense=a[4],role=a[5],old_model=a[6],base_status=a[7],gloss=gloss,
                documented_model=f"stage643:model:{fa}:en:{suffix}",documented_first_component=component,
                development_only=True,authority="exact_confirmed_archive_scope",frequency_F=None,
                source=dict(publisher=url,
                route=g["route"],MED_locator=entry,Latin_edition=LS_URL,Latin_sha256=LS_PIN,
                earlier=[dict(node=n,head=LATIN[n][0],hash=sha256(latin[n]).hexdigest()) for n in ancestors],
                native_edition_sha256=NATIVE["en"],line=line,slot=slot,raw_sha256=d),decision_reason=why))
    receipt=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,route_batch_sha256=ROUTE_PIN,med_locator_sha256=MED_PIN,
        bindings=len(output),records=output,
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(len(output))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","blockers","routes","med","source","en","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
