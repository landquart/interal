"""Reproduce twelve Russian exact recipient formation bindings, no membership or frequencies."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sqlite3
from reopen_classical_model_chains import E,H,LS_URL
from inventory_model_frequency_scopes import digest
from load_stage643_reviewed_model_batches import EXCLUSIONS

HEAD="7611080b6fab777279ef50d2a0cf7c06d3723864"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
TRIAGE="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
BLOCKERS="dba2dd12c1ed5270b598348831141f0e6763fb44c6d123c920c1e0a5f9e04a2a"
RU="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
LS="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
from urllib.parse import quote

def russian_lex(w):
    return f"https://lexicography.online/{quote(w[0])}/{quote(w)}"

def k(w):
    return "https://lexicography.online/explanatory/kuznetsov/"+quote(w[0])+"/"+quote(w)

CASES={
"12040":("tex","текстура","noun","texture","n48063",("n48055",),"latin-pivot:textura","-tura",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/tekstura","https://publications.hse.ru/pubs/share/folder/az4qlfk130/69672895.pdf#page=3"),
 "Kuznetsov gives the technical material organization sense and names Latin textura. The Latin head explicitly derives the noun from texere; this is the -tura branch, not the textile-adjective branch or computer graphics reading."),
"12041":("tex","контекст","noun","context","n10801",("n10806","n48055"),"prefix:together:con","con-",
 ("https://ruslang.ru/sites/default/files/doc/normativnyje_slovari/slovar_inostr_slov.pdf#page=905",k("контекст"),"https://ruins.magazines.gorky.media/nlo/2010/2/antropologiya-konteksta-k-istorii-obshheponyatnyh-ponyatij-v-filologii.html"),
 "The Russian Academy dictionary and Kuznetsov specifically attest the coherent linguistic passage from Latin contextus; the historical study and Lewis–Short distinguish the noun contextus from the participle and trace it through contexere. First con- precedes nominalization; general circumstances and other senses are excluded."),
"11352":("struct","структура","noun","structure","n45624",("n45638",),"latin-pivot:structura","-ura",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/struktura","https://www.hse.ru/data/2011/02/22/1208571833/main2.pdf#page=145"),
 "Kuznetsov confirms both the organization of interacting parts and the Latin structura lineage, whose original arrangement sense is discussed by the HSE monograph. Lewis–Short directly identifies struere as source; the first model is -ura and distinct from con-struere."),
"11353":("struct","структурный","adj","structural","n45624",("n45638",),"latin-pivot:structura","-ura",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/struktura",k("структурный")),
 "Kuznetsov lists the Russian relational adjective under структура, itself from Latin structura. The -ura noun family is historically prior to the recipient adjective suffix and to any construction-model comparison."),
"11357":("struct","обструкция","noun","obstruction","n31928",("n31924","n45638"),"prefix:against:ob","ob-",
 ("https://gufo.me/dict/shansky/"+quote("обструкция"),k("обструкция")),
 "Kuznetsov attests the precise intentional obstruction/protest reading, with Shansky’s French obstruction from Latin obstructio. The pinned Latin noun explicitly refers to obstruo, so ob- on struere is first. No medical obstruction reading was selected."),
"11364":("struct","деструктивный","adj","destructive","n13471",("n45638",),"prefix:away:de","de-",
 (k("деструкция"),"https://psychology_pedagogy.academic.ru/5618/"+quote("Деструктивный")),
 "Kuznetsov lists the destructive adjective specifically under the nonmedical destruction reading of деструкция, names Latin destructio, and the specialist dictionary independently confirms the destructive/nonproductive reading traced to the same Latin base. Earliest de- on struere is attested by destruo."),
"12554":("vert","инверсия","noun","inversion","n24739",("n24733","n50654"),"prefix:direction:in","in-",
 ("https://terminy.info/russian-language/explanatory-dictionary-kuznecova/inversiya",russian_lex("инверсия")),
 "Kuznetsov and the Small Academic Dictionary attest the precise stylistic word-order inversion, attributed to Latin inversio. The Latin noun explicitly refers to invertere with in- on vertere. Other inversion operations are not assigned."),
"12553":("vert","конверсия","noun","conversion","n11004",("n10997","n50654"),"prefix:together:con","con-",
 ("https://lexicography.online/explanatory/"+quote("к")+"/"+quote("конверсия"),"https://new.ras.ru/upload/iblock/660/2lcvr2bngy8vljar9quchtierzjp2g93.pdf#page=17","https://www.id-yug.com/images/id-yug/Book_id-yug/490-f.pdf#page=65"),
 "Kuznetsov connects industrial conversion to Latin conversio; the Russian Academy monograph gives the corresponding Krysin industrial sense and the proceedings passage attests the narrower defense-industry case. The first con-verto formation predates the action noun; the finance and grammatical meanings are excluded."),
"10885":("solu","абсолютный","adj","absolute","n223",("n222","n44698"),"prefix:separation:ab","ab-",
 ("https://www.slovorod.ru/etym-shansky/esrja-mgu/_pdf/red-shanski-01.pdf#page=22","https://lexicography.online/etymology/shansky/"+quote("а")+"/"+quote("абсолютный")),
 "The Moscow University etymological dictionary explicitly attests the independent or unconditional adjective, from German absolut and Latin absolutus. The pinned verb ab-solvo gives the prefix model before the participial and adjectival developments. No older absolute-monarch homonym was substituted."),
"10886":("solu","абсолютизм","noun","absolutism","n223",("n222","n44698"),"prefix:separation:ab","ab-",
 ("https://djvu.online/file/ILACZeYoy98U4","https://www.slovorod.ru/etym-shansky/esrja-mgu/_pdf/red-shanski-01.pdf#page=21"),
 "The Moscow University etymological dictionary records the political noun undelimited monarchy via French absolutisme from absolu. First ab- on Latin solvere precedes participle absolūtus and the modern -isme. No equivalence to a philosophical usage is inferred."),
"9324":("port","репортёр","noun","news reporter","n41212",("n37152",),"prefix:back:re","re-",
 ("https://www.slovorod.ru/etym-shansky/shan-r.htm","https://www.merriam-webster.com/dictionary/report","https://gufo.me/amp/dict/shansky/"+quote("репортер")),
 "Shansky describes the newspaper worker loan through French from the English reporter on report; Merriam–Webster explicitly gives Latin reportare from re- and portare, before the agent suffix. The archived news worker is not the financial transaction репорт."),
"3322":("curr","экскурсия","noun","excursion, trip, visit, journey, sightseeing, hike, outing (brief recreational trip)","n16750",("n16753","n12030"),"prefix:out:ex","ex-",
 (russian_lex("экскурсия"),"https://mes.msu.ru/images/pdf/op/mp.pdf#page=63"),
 "The Small Academic Dictionary, Kuznetsov and Ushakov attest the physical trip/outing from Latin excursio, with the university textbook describing the historical progression to a recreational outing. Lewis–Short connects excursio to ex-curro, first ex- on currere. The museum tour commentary and group senses are not selected."),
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
    latin_pins={"n48063":"textura","n48055":"texo","n10801":"contexo","n10806":"contextus2",
        "n45624":"structura","n45638":"struo","n31928":"obstruo","n31924":"obstructio","n13471":"destruo",
        "n24739":"inverto","n24733":"inversio","n50654":"verto","n11004":"converto","n10997":"conversio",
        "n223":"absolvo","n222":"absolutus","n44698":"solvo","n41212":"reporto","n37152":"porto",
        "n16750":"excurro","n16753":"excursio","n12030":"curro"}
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
