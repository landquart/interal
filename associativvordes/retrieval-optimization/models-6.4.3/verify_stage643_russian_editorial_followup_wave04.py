"""Reproduce six Russian exact recipient formation bindings, no membership or frequencies."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="5bafc6f1c58305fb02422745d5fc686a0123f89f"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
BLOCKERS="7eda2522cff72a6b4d1f7b11b15b2bedd84a8d8ce42200a22cb7670855ff1efc"
RU="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
LS="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
from urllib.parse import quote

def russian_lex(w):
    return f"https://lexicography.online/{quote(w[0])}/{quote(w)}"

CASES={
"2536":("ced","рецессия","noun","recession (a period of reduced economic activity)","n40530",("n40558","n40560","n7275"),"prefix:back:re","re-",
 ("https://terminy.info/russian-language/historical-dictionary-of-russian-language-gallicisms/recessiya","https://www.duden.de/rechtschreibung/Rezession"),
 "The historical Russian dictionary of Gallicisms explicitly records the borrowed economic sense and French/German source branches, both ultimately from Latin recessio. The earlier recedo, with re- on cedere, is identified by the historical Latin entries; no adjacent recession meanings are selected."),
"2538":("ced","эксцесс","noun","extreme manifestation of something, incident or abnormality","n16644",("n16668","n7275"),"prefix:out:ex","ex-",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/ekscess",),
 "Kuznetsov’s first reading exactly matches the archive extreme manifestation, which the editor assigns to Latin excessus. Lewis–Short explicitly derives that noun from ex-cedo; the dictionary’s separate negative social incident is not selected."),
"5014":("grad","прогрессивный","adj","progressive","n38676",("n38680","n19798"),"prefix:forward:pro","pro-",
 ("https://lexicography.online/explanatory/kuznetsov/"+quote("п")+"/"+quote("прогрессивный"),"https://gufo.me/dict/shansky/"+quote("прогресс")),
 "Kuznetsov ties the exact forward-looking or progress-promoting reading to progress. Shansky identifies Latin progressus from progredi and the ancient verb plainly preserves pro- on gradi. The first model is shared with the existing Russian progress noun, not the later adjective ending."),
"5007":("grad","деградация","noun","degradation","n19798",("n19801",),"prefix:down:de","de-",
 ("https://djvu.online/file/WcfVohymqcDQm","https://www.cnrtl.fr/etymologie/d%C3%A9gradation"),
 "The Moscow University historical dictionary discusses the earlier demotion and the subsequent decline reading, tracing degradatio to Medieval Latin degradare with downward de- plus gradior. The medieval explicit formation is documented by the editorial source; Lewis–Short authenticates the ancient gradior and gradus bases, not the medieval head. The contemporary decline sense is selected."),
"12039":("tex","текстиль","noun","textiles","n48056",("n48055",),"latin-pivot:textilis","textilis_deverbal_adjective",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/tekstil","https://www.cnrtl.fr/etymologie/textile"),
 "Kuznetsov’s collective woven-products sense is explicitly from Latin textile, the substantive of the prior textilis adjective. TLFi and the pinned Latin dictionary both give its earlier formation on texere. The textile-worker homograph and industry use are not selected."),
"12047":("tex","текстильный","adj","textile","n48056",("n48055",),"latin-pivot:textilis","textilis_deverbal_adjective",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/tekstil","https://www.cnrtl.fr/etymologie/textile"),
 "Kuznetsov lists the adjective precisely in the textile goods noun article. The older base is Latin textilis from texere, which already carries its own adjective formation before Russian textile nominal/adjective developments."),
}

def read_gz(path,pin):
    b=gzip.decompress(path.read_bytes())
    if sha256(b).hexdigest()!=pin:raise ValueError(f"{path.name}: pin mismatch")
    return map(json.loads,b.splitlines())
def run(work,base,triage,blockers,native,source,out):
    if (digest(base),digest(native),digest(source))!=(BASE,RU,LS):raise ValueError("archive or dictionary edition drift")
    known={f"et11:membership:{k}" for k in CASES}
    a={r["scope"]: (g,r) for g in read_gz(triage,TRIAGE) if g["language"]=="ru"
       for r in g["pending_development_readings"] if r["scope"] in known}
    b={s:g for g in read_gz(blockers,BLOCKERS) if g["language"]=="ru"
        and g["first_actual_blocker"]=="earliest_model_documentation_needed"
        for s in g["scopes_awaiting_current_formative_proof"] if s in known}
    if set(a)!=known or set(b)!=known:raise ValueError("selected development scope not pending")
    excluded=set()
    for n in EXCLUSIONS:
        with gzip.open(work/n,"rt") as f:excluded.update((x["language"],x["word"].casefold()) for x in map(json.loads,f))
    need={q[0][1] for _,r in a.values() for q in r["native_article_pointers"]}
    lines={}
    with gzip.open(native,"rb") as f:
        for i,line in enumerate(f,1):
            if i in need:lines[i]=line
            if len(lines)==len(need):break
    needls={node for q in CASES.values() for node in (q[4],*q[5])}
    latin={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in needls}
    latin_pins={"n40530":"recedo","n40558":"recessio","n40560":"recessus2","n7275":"cedo1",
        "n16644":"excedo","n16668":"excessus","n38676":"progredior","n38680":"progressus2","n19798":"gradior",
        "n19801":"gradus","n48056":"textilis","n48055":"texo"}
    if set(latin)!=set(latin_pins):raise ValueError("classical microsource absent")
    for node,key in latin_pins.items():
        if ('key="'+key+'"').encode() not in latin[node]:raise ValueError("classical microsource drift")
    def record_node(node):
        q=latin[node]
        return dict(node=node,head=H.search(q)[1].decode(),sha256=sha256(q).hexdigest())
    rows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i in sorted(known):
            fac,word,pos,native_gloss,head,before,key,component,urls,why=CASES[i.rsplit(":",1)[1]]
            f=f"et11:family:{fac}";g,r=a[i];old=b[i]["old_model"]
            if ((g["archival_group"],g["family"],r["word"],r["archival_POS"])!=(old,f,word,pos)
                or (("ru",word.casefold()) in excluded)):
                raise ValueError("wrong family, archived reading or excluded recipient")
            choices=[]
            for (p0,l0,h0),viable in r["native_article_pointers"]:
                native_line=lines[l0];n0=json.loads(native_line)
                for slot0 in viable:
                    if native_gloss in n0["senses"][slot0].get("glosses",()):
                        choices.append((p0,l0,h0,native_line,n0,slot0))
            ((pin,li,hash0,line,n,slot),)=choices
            s=n["senses"][slot]
            if ((pin,sha256(line).hexdigest(),n["word"],n["lang_code"],n["pos"])!=(RU,hash0,word,"ru",pos)
                or s.get("form_of") or s.get("alt_of")):raise ValueError("exact dictionary row drift")
            q=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not q or q[:3]!=(f,"ru",word) or q[5]=="base" or q[6:8]!=(old,"derivative_working_only"):
                raise ValueError("not a development derivative in the exact archive")
            meta=json.loads(q[8]);gloss=meta["gloss"]
            if meta["source_status"]!="confirmed" or (r["exact_literal_slots"] and gloss not in s["glosses"]):raise ValueError("archival gloss drift")
            rows.append(dict(scope=i,family=f,language="ru",word=word,lexeme=q[3],sense=q[4],role=q[5],old_model=old,base_status=q[7],gloss=gloss,
                documented_model=f"stage643:model:{fac}:ru:{key}",documented_first_component=component,development_only=True,
                authority="exact_confirmed_archive_scope",frequency_F=None,decision_reason=why,
                source=dict(publisher=urls[0],related_publishers=list(urls[1:]),donor_lookup_hints=r["explicit_donor_lookup_hints"],Latin_edition=LS_URL,
                    Latin_sha256=LS,entry=record_node(head),earlier=[record_node(t) for t in before],
                    classical_evidence_role="supporting_base_only_medieval_first_branch_editorial" if i.endswith(":5007") else "first_branch_head",
                    native_edition_sha256=RU,line=li,slot=slot,raw_sha256=hash0,native_gloss=native_gloss,
                    lexical_scope_basis="literal archive slot" if gloss==native_gloss else "reviewed bilingual head plus exact independent Russian editorial sense")))
    proof=dict(head=HEAD,archival_blocker_input_sha256=BLOCKERS,triage_input_sha256=TRIAGE,records=rows,bindings=len(rows),
        production_changed=False,global_representative_certified=False,membership_changed=False,frequency_changed=False,
        applied_to_experimental_registry=False,protected_scores_accessed=False)
    out.write_text(json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(len(rows))
if __name__=="__main__":
    arg=ArgumentParser(description=__doc__)
    for n in ("work","base","triage","blockers","native","source","out"):arg.add_argument("--"+n,type=Path,required=True)
    run(**vars(arg.parse_args()))
