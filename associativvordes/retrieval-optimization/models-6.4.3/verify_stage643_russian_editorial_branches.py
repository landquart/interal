"""Reproduce eleven Russian exact recipient formation bindings, no membership or frequencies."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="18be5ec8b6e82ef3373a5e3e05b86b6c4bb0a2ba"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
BLOCKERS="68c6e854e1cdba32c3eb6e755b2c3bec452a76deec3c03e0430f3158a8ba94d5"
RU="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
LS="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
CASES={
"1652":("ag","актёр","noun","actor, player, performer","n621",("n1605",),"latin-pivot:actor","-tor:agent",
  ("https://gufo.me/dict/vasmer/%D0%B0%D0%BA%D1%82%D0%B5%D1%80","https://www.cnrtl.fr/etymologie/acteur"),
  "The archival theatre and film performer is Vasmer and Shansky's French loan. TLFi attests the exact older theatrical reading in Latin actor, and not the homographic Roman proper name. It continues the established agent noun model on agere."),
"4480":("form","реформа","noun","reform","n40829",("n18566",),"prefix:back:re","re-",
  ("https://gufo.me/dict/vasmer/%D1%80%D0%B5%D1%84%D0%BE%D1%80%D0%BC%D0%B0","https://www.cnrtl.fr/etymologie/r%C3%A9forme","https://www.cnrtl.fr/etymologie/r%C3%A9former"),
  "Vasmer links the Russian transformation noun to French réforme, whose corresponding action use TLFi traces via réformer to Latin reformare, re-formare. The specified sense is change or reform and not the old military dismissal; re- is the first defining prefixed branch from the form- root."),
"5806":("jur","юриспруденция","noun","jurisprudence","n25389",("n25395","n39246"),"latin-pivot:jurisprudentia","prudentia:lexical_compound",
  ("https://gufo.me/dict/vasmer/%D1%8E%D1%80%D0%B8%D1%81%D0%BF%D1%80%D1%83%D0%B4%D0%B5%D0%BD%D1%86%D0%B8%D1%8F",),
  "Vasmer and the academic Russian dictionary record the legal science noun and its Latin donor, including Polish transmission. Lewis–Short explicitly records jūris-prūdentia and the syntactic prūdentia jūris wording. Oblique jūris is inflection; the first word-formation is the legal knowledge compound."),
"9314":("port","транспорт","noun","transport, transportation","n48870",(),"prefix:across:trans","trans-",
  ("https://lexicography.online/explanatory/kuznetsov/%D1%82/%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BF%D0%BE%D1%80%D1%82","https://www.slovorod.ru/etym-chernykh/_pdf/russ-hist-etym-chernykh-2.pdf#page=257","https://www.cnrtl.fr/etymologie/transport"),
  "Kuznetsov attests the uncountable transport action and its transportare parent; Chernykh records this recipient meaning historically. It continues trans-portare regardless of the precise European intermediary, without taking the consignment or vessel senses."),
"9315":("port","транспортировать","verb","to transport","n48870",(),"prefix:across:trans","trans-",
  ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/transportirovat","https://www.slovorod.ru/etym-chernykh/_pdf/russ-hist-etym-chernykh-2.pdf#page=257"),
  "Kuznetsov gives the exact Russian verb and explicit Latin transportare origin; Chernykh attests the later Russian verb alongside the noun. The first lexical formation is trans- on portare, before the Russian verbal ending."),
"9321":("port","транспортный","adj","transportation, transport, shipping","n48870",(),"prefix:across:trans","trans-",
  ("https://lexicography.online/explanatory/kuznetsov/%D1%82/%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BF%D0%BE%D1%80%D1%82","https://www.slovorod.ru/etym-chernykh/_pdf/russ-hist-etym-chernykh-2.pdf#page=257"),
  "Kuznetsov lists the Russian relational adjective under the transport noun explicitly associated with Latin transportare, and Chernykh records the contemporaneous adjectival lineage. Its added Russian adjective ending postdates the first Latin trans- formation."),
"9317":("port","экспорт","noun","export","n17096",(),"prefix:out:ex","ex-",
  ("https://gufo.me/dict/vasmer/%D1%8D%D0%BA%D1%81%D0%BF%D0%BE%D1%80%D1%82","https://www.cnrtl.fr/etymologie/exporter"),
  "The exact Russian trade action noun is attested by the Smaller Academic Dictionary. Shansky records the English source ultimately from Latin exportare. Earliest ex- on portare is prior to later nominalization; the amount and computing readings are not selected."),
"9323":("port","экспортёр","noun","exporter","n17096",(),"prefix:out:ex","ex-",
  ("https://gufo.me/dict/ushakov/%D1%8D%D0%BA%D1%81%D0%BF%D0%BE%D1%80%D1%82%D0%B5%D1%80","https://www.cnrtl.fr/etymologie/exporter"),
  "The Ushakov and Kuznetsov recipient entry records the exporting person or organization and editorially identifies the French donor. TLFi attests the trade verb exporter from Latin ex-portare; the later agent suffix is not the first formation."),
"11359":("struct","реконструкция","noun","reconstruction (act of restoring)","n10654",(),"prefix:together:con","con-",
  ("https://gufo.me/amp/dict/kuznetsov/%D1%80%D0%B5%D0%BA%D0%BE%D0%BD%D1%81%D1%82%D1%80%D1%83%D0%BA%D1%86%D0%B8%D1%8F","https://www.duden.de/rechtschreibung/Rekonstruktion","https://www.cnrtl.fr/etymologie/reconstruire"),
  "Kuznetsov links the rebuilding or reconstruction action to the reconstructing verb, not the finished product. The French lineage shows re- added to already formed construire from Latin con-struere. This is the established first con- model."),
"11360":("struct","реконструировать","verb","to reconstruct","n10654",(),"prefix:together:con","con-",
  ("https://gufo.me/amp/dict/kuznetsov/%D1%80%D0%B5%D0%BA%D0%BE%D0%BD%D1%81%D1%82%D1%80%D1%83%D0%B8%D1%80%D0%BE%D0%B2%D0%B0%D1%82%D1%8C","https://www.duden.de/rechtschreibung/rekonstruieren","https://www.cnrtl.fr/etymologie/construire"),
  "Kuznetsov establishes the recipient reconstruct meaning and the re- plus construere bases; the pinned Russian historical hint matches the German verb whose published history confirms the French route. Both preserve prior Latin con-struere, not first re-."),
"11495":("tag","контактировать","verb","to be in contact","n10824",("n10722",),"prefix:together:con","con-",
  ("https://lexicography.online/%D0%BA/%D0%BA%D0%BE%D0%BD%D1%82%D0%B0%D0%BA%D1%82","https://www.duden.de/rechtschreibung/kontaktieren","https://www.cnrtl.fr/etymologie/contact"),
  "The Russian dictionary article links contactirovat' explicitly to kontakt, whose French and German donor variants both continue contactus. The pinned Latin article identifies the noun as deriving from contingo1 on tango, not the unrelated moistening verb. Earliest con- predates the Russian verbal ending."),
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
    for node,needle in {"n621":b'key="actor1"', "n1605":b'key="ago"', "n40829":b'key="reformo"', "n18566":b'key="forma"', "n25389":b'key="jurisprudentia"', "n25395":b'key="jus2"', "n39246":b'key="prudentia"', "n48870":b'key="transporto"', "n17096":b'key="exporto"', "n10654":b'key="construo"', "n10824":b'key="contingo1"', "n10722":b'key="contactus2"'}.items():
        if needle not in latin[node]:raise ValueError("classical microsource drift")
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
            ((pin,li,hash0),viable),=r["native_article_pointers"]
            line=lines[li];n=json.loads(line)
            slot,=[q for q in viable if native_gloss in n["senses"][q].get("glosses",())]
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
