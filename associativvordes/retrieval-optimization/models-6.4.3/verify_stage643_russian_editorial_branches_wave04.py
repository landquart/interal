"""Reproduce twelve Russian exact recipient formation bindings, no membership or frequencies."""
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
"4479":("form","деформация","noun","deformation","n12733",("n18596","n18566"),"prefix:away:de","de-",
  ("https://ruslang.ru/doc/anikin/Anikin-RES-XIII.pdf#page=307","https://journals.rcsi.science/2073-6681/article/view/285708/ru_RU"),
  "The archived physical deformation result fits Anikin’s historical account of alteration of shape or volume from the action noun deformatio. The publication explicitly connects it to the prefixed verb deformare; Lewis–Short distinguishes the relevant misshaping verb from the homographic shaping verb."),
"4481":("form","трансформация","noun","transformation","n48788",("n18596",),"prefix:across:trans","trans-",
  ("https://lexicography.online/explanatory/"+quote("т")+"/"+quote("трансформация"),"https://rkiff.philol.msu.ru/wp-content/uploads/2020/05/%D0%93%D0%B0%D1%80%D0%B1%D0%BE%D0%B2%D1%81%D0%BA%D0%B8%D0%B9.pdf#page=359"),
  "The MAS and Kuznetsov attest the exact reshaping or transformation noun and Latin transformatio. Garbovsky relates it to transformare, attested as trans-formo in Lewis–Short. The stage record excludes voltage and theatrical senses."),
"4487":("form","трансформировать","verb","to transform, to convert","n48788",("n18596",),"prefix:across:trans","trans-",
  ("https://oross.ruslang.ru/abc/part/te?end=14133&start=14083","https://www.duden.de/rechtschreibung/transformieren"),
  "The Russian Academy orthographic portal attests the precise Russian verb’s route through German transformieren to Latin transformo. Duden and Lewis–Short establish trans- on formare; the Russian verbal ending postdates that branch."),
"9316":("port","импорт","noun","import","n21985",("n37152",),"prefix:direction:in","in-",
  (russian_lex("импорт"),"https://slovorod.ru/etym-shansky/esrja-mgu/_pdf/red-shanski-07.pdf#page=61"),
  "Shansky and Ushakov document the trade action and the English loan, ultimately from Latin importare, the inward prefix on portare. The record is the importation act, not the collective imported goods or a computing reading."),
"9322":("port","импортёр","noun","importer","n21985",("n37152",),"prefix:direction:in","in-",
  ("https://slovorod.ru/etym-shansky/esrja-mgu/_pdf/red-shanski-07.pdf#page=61","https://terminy.info/russian-language/ushakovs-explanatory-dictionary/importer",russian_lex("импорт")),
  "Moscow University’s historical dictionary attests Russian reshaping of the English agent noun importer from the trade verb import. Ushakov confirms the recipient reading; the first model is Latin importare from portare, before the English and Russian agent formation."),
"9319":("port","депортация","noun","deportation","n13211",("n37152",),"prefix:away:de","de-",
  ("https://gramota.ru/meta/deportatsiya","https://www.cnrtl.fr/definition/d%C3%A9portations","https://www.duden.de/rechtschreibung/deportieren"),
  "Gramota’s Kuznetsov head gives the forced removal reading, also present in TLFi’s French noun and Duden’s verb. The pinned Latin deporto attests the exile branch, with de- on portare before the corresponding action-noun ending. No exact immediate channel for the Russian borrowing is inferred."),
"2533":("ced","концессия","noun","concession","n9766",("n9793","n7275"),"prefix:intensive:con","con-",
  ("https://gufo.me/dict/shansky/"+quote("концессия"),"https://old.bigenc.ru/law/text/2094412"),
  "The Russian Encyclopedia binds the government resource-exploitation agreement. Shansky documents German or French transmission from concessio on concedere; Lewis–Short identifies concessio and the con- formation on cedere. No different commercial franchise reading is assigned."),
"11837":("ten","абстиненция","noun","abstinence","n242",("n241","n47770"),"prefix:away:ab","ab-",
  ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/abstinenciya",),
  "Kuznetsov attests the exact complete abstention from alcohol and its Latin abstinentia source. Lewis–Short states that the noun derives from abs-tineo, the away/abstention branch of tenere, before nominal formation."),
"11839":("ten","абстинентный","adj","abstinence; abstinent","n242",("n241","n47770"),"prefix:away:ab","ab-",
  ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/abstinenciya",),
  "Kuznetsov lists the adjective precisely under the abstinence noun, itself from Latin abstinentia; the earliest source branch is abs-tineo. Recipient relational use is kept distinct from any unsupported specialist reading."),
"8875":("pend","пенсия","noun","pension","n34536",("n34485",),"latin-pivot:pensio","pensio_deverbal_nominalization",
  (russian_lex("пенсия"),),
  "Fasmer and Shansky trace the recipient retirement or disability payment to Latin pensio, identified by Lewis–Short as an action noun from the paying/weighing pendo. Immediate Polish or possible German transmission does not change the first model. The retirement state, a separate local dictionary slot, is not selected."),
"8877":("pend","пенсионный","adj","pension; pensionary","n34536",("n34485",),"latin-pivot:pensio","pensio_deverbal_nominalization",
  (russian_lex("пенсия"),),
  "Kuznetsov and Ozhegov place the Russian relational adjective under the retirement payment noun, with Fasmer and Shansky connecting that noun to the Latin action noun pensio. The adjective takes the same earliest branch, before the Russian adjective ending."),
"9233":("pon","диспозиция","noun","disposition (of troops, etc.)","n14341",("n37010",),"prefix:apart:dis","dis-",
  ("https://djvu.online/file/CSjcOtEz5nIVa",),
  "The Russian historical reference dictionary explicitly connects a written military arrangement plan to Latin dispositio. The arranging verb is dis-pono in Lewis–Short, earlier than the noun; only the archived arrangement slot, not the marching order or general disposition slots, is selected."),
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
    latin_pins={"n12733":"deformo2","n18596":"formo","n18566":"forma","n48788":"transformo",
        "n21985":"importo","n37152":"porto","n13211":"deporto","n9766":"concedo","n9793":"concessio","n7275":"cedo1",
        "n242":"abstineo","n241":"abstinentia","n47770":"teneo","n34536":"pensio","n34485":"pendo","n14341":"dispono","n37010":"pono"}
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
