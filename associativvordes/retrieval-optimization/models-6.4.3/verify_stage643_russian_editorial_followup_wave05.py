"""Reproduce eight Russian exact recipient formation bindings, no membership or frequencies."""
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

ORD=("https://www.duden.de/rechtschreibung/koordinieren","https://www.cnrtl.fr/etymologie/coordonner")
PAC=("https://lexicography.online/etymology/shansky/"+quote("п")+"/"+quote("пацифизм"),"https://www.cnrtl.fr/etymologie/pacifique")
CASES={
"8537":("ordin","координата","noun","coordinate","n32944",("n32943","n32947"),"prefix:together:con","con-",
 (russian_lex("координата"),*ORD),
 "Ushakov and Uspensky explicitly decompose the modern mathematical term into together co- and the Latin ordered branch ordinatus, with TLFi’s earliest mathematical use independently attested. Lewis–Short authenticates the ancient base only. The first co- model is on ordin-; address or whereabouts is excluded."),
"8538":("ordin","координация","noun","coordination, dispatching, managing","n32944",("n32947",),"prefix:together:con","con-",
 (russian_lex("координация"),russian_lex("координировать"),*ORD),
 "Ozhegov gives the action noun beside the exact coordination verb, whose comparable French explicitly adds co- to ordonner and whose German source lists medieval coordinare from Latin ordinare. The first co- branch is secured without deciding the exact transfer route or adding the physiology-specific readings."),
"8543":("ordin","координатор","noun","coordinator (one who coordinates)","n32944",("n32947",),"prefix:together:con","con-",
 ("https://ruslang.ru/doc/lopatin-uluxanov.pdf#page=287",k("координатор"),*ORD),
 "Lopatin and Ulukhanov explicitly derive the Russian agent noun from координировать with -атор and Kuznetsov confirms the person reading. Earlier co- on ordin- precedes the donor agreement verb and the Russian agent ending. Lewis–Short authenticates the ancient base only."),
"8544":("ordin","координировать","verb","to coordinate","n32944",("n32947",),"prefix:together:con","con-",
 (k("координировать"),russian_lex("координата"),*ORD),
 "Kuznetsov confirms the agreement verb; Uspensky connects it with the co- plus ordin- branch, independently documented by TLFi and Duden for their respective exact donor forms. The Russian ending is later. Lewis–Short supplies the ancient ordinare base only."),
"9222":("pon","компонент","noun","component, constituent (smaller, self-contained part of larger entity)","n9647",("n37010",),"prefix:together:con","con-",
 (russian_lex("компонент"),),
 "Kuznetsov and MAS identify the precise noun constituent and its Latin compositional participle componens. Lewis–Short gives com-pono and the unassimilated conp- as a variant, establishing the existing together model before the participial ending."),
"11039":("spec","инспекция","noun","inspection","n23931",("n23916","n44917"),"prefix:direction:in","in-",
 (russian_lex("инспекция"),"https://lexicography.online/etymology/shansky/"+quote("и")+"/"+quote("инспекция")),
 "The MAS and Ushakov distinguish the action inspection from the agency or committee. Shansky identifies French inspection from Latin inspectio and inspicere. The pinned Latin entries support the first in- formation on specio before nominalization."),
"8577":("pac","пацифизм","noun","pacifism","n33307",("n34250","n17516"),"latin-pivot:pacificus","facere_compound",
 (russian_lex("пацифизм"),*PAC),
 "Kuznetsov defines the antiwar movement; Shansky documents French pacifisme from pacifique and the underlying Latin pacificus compound of pax and facere. The transparent paci- stem in this archived scope is retained; no broader peace correspondence is inferred."),
"8578":("pac","пацифист","noun","pacifist","n33307",("n34250","n17516"),"latin-pivot:pacificus","facere_compound",
 ("https://ponjatija.ru/node/13473","https://www.cnrtl.fr/etymologie/pacifiste",*PAC),
 "The Russian dictionary of foreign words documents the antiwar advocate and its French pacifiste route. Whether the immediate French step is pacifisme or pacifique, the two documented descriptions reach the same prior Latin pacificus compound, whose peace and making stems are independently checked."),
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
    latin_pins={"n32944":"ordino","n32943":"ordinatus","n32947":"ordo","n9647":"compono","n37010":"pono",
        "n23931":"inspicio","n23916":"inspectio","n44917":"specio","n33307":"pacificus","n34250":"pax1","n17516":"facio"}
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
                    classical_evidence_role="supporting_base_only_later_branch_editorial" if fac=="ordin" else "first_branch_head",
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
