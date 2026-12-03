"""Attest the first Latin verbal chain and the distinct French professional suffix."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import tarfile
from audit_english_gcide_historical_cues import ARCH, ENT, ETY, POS, URL, text
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK, digest, dump, sql
from reopen_classical_model_chains import E, LS_PIN, LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="dentitio-and-dentiste-exact-recipient-readings"
SOURCES={
 "de-dentition":("a8f545606fcda401fb970de62e4379fadefb7da4e92ae566de3a4e81cc81a0b1",
    "https://www.duden.de/rechtschreibung/Dentition",("Zahndurchbruch; das Zahnen","lateinisch dentitio")),
 "fr-dentition":("ce72f4aa8dd813c28f6d50d69eeb8b3a4a1c7cac76f308d18039cc76b826b584",
    "https://www.cnrtl.fr/etymologie/dentition",("poussée des dents","1864 synon. denture","Empr. au lat. impérial dentitio")),
 "es-denticion":("12adb5aa985a8ca27f9d9f6fd7ca95e6ce99d41b7ca2266ac920949a3386f0c0",
    "https://lalengua.es/d/academia-1884/dentici%C3%B3n",("Del lat. dentitio.","Acción y efecto de endentecer")),
 "it-dentizione":("82bb57f8403fd58303f20ce0b3086fb91f70d2d8ea58a3947f6111a21bddf525",
    "https://www.treccani.it/vocabolario/dentizione/",("dentitio -onis, der. di dens dentis","processo di formazione dei denti")),
 "it-dentizione-med":("fe01819c635aaa5c6c5d55b5ae695f9bf01df8f4814f7651414cac44fd216178",
    "https://www.treccani.it/enciclopedia/dentizione_(Dizionario-di-Medicina)/",("La comparsa dei denti",)),
 "de-dentist":("d1ced69c618bc358a2bffe5babd11bed4b8eb0d46c7ab61baea60ba1622e0376",
    "https://www.duden.de/rechtschreibung/Dentist",("Zahnarzt ohne Hochschulprüfung","französisch dentiste")),
 "fr-dentiste":("0bf21b614b7e33a8a0ae1846464e5321bd475a2d8e5b800dba5f7a2f8b8b6f3b",
    "https://www.cnrtl.fr/etymologie/dentiste",("Dér. de dent","suff. -ïste")),
}
CASES={
 "3541":("en","dentition","The set of natural teeth of an individual.",[]),
 "3551":("de","Dentition","Durchbruch/Hervorkommen der Zähne; Zahnung",["de-dentition"]),
 "3557":("fr","dentition","dentition",["fr-dentition"]),
 "3567":("es","dentición","dentition, teething",["es-denticion"]),
 "3575":("it","dentizione","fuoriuscita dei denti",["it-dentizione","it-dentizione-med"]),
 "3550":("de","Dentist","nichtapprobierter Zahnbehandler",["de-dentist","fr-dentiste"]),
}
def run(work,member,lewis,editors,gcide):
    if (digest(member),digest(lewis),digest(gcide))!=(MEMBER_LOCK,LS_PIN,ARCH):
        raise ValueError("fixed archive or dictionary changed")
    tar_name,offset="gcide-0.54/CIDE.D",989598
    with tarfile.open(gcide,"r:xz") as t:
        enc=t.extractfile(tar_name).read()
    first=ENT.match(enc,offset)
    nxt=ENT.search(enc,first.end()) if first else None
    d=enc[offset:nxt.start()] if nxt else b""
    pin="90a65c65f097d23f02d40636eb1810bfc9dea75db0a0a7226cd283f65fdf6b9e"
    if (sha256(d).hexdigest()!=pin or text(first[1])!="Dentition" or text(POS.search(d)[1])!="n."
        or "fr. dentire to cut teeth" not in text(ETY.search(d)[1]) or "The system of teeth" not in text(d)):
        raise ValueError("English zoological noun reading or its donor chain changed")
    exp={b"n13127":b"<etym>1. dentio</etym>",b"n13124":b"<pos>v. n.</pos> <etym>dens</etym>"}
    latin={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in exp}
    if set(latin)!=set(exp) or any(v not in latin[k] for k,v in exp.items()) or b"a teething, dentition" not in latin[b"n13127"]:
        raise ValueError("Latin tooth verb -> noun chain drift")
    chain=[LS_URL,[[k.decode(),sha256(latin[k]).hexdigest()] for k in sorted(latin)]]
    refs={k:editorial(k+".html",*s,editors) for k,s in SOURCES.items()}
    arc=locked(work,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(work,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]
    with sql(member) as conn:
        for i,(l,word,gloss_cue,names) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            occupation=i=="3550"
            donor="dentiste" if occupation else "dentitio"
            if ((a["language"],a["word"],a["family"],d["sense"])!=(l,word,"et11:family:dent",a["gloss"])
                or (not a["gloss"].endswith(gloss_cue) if occupation else a["gloss"]!=gloss_cue)
                or donor not in d["formal_chain"] or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:dent:{l}:"+("french-pivot:dentiste" if occupation else "latin-pivot:dentio")
            if a["documented_model"] not in (None,model):
                raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and r["scopes_awaiting_current_formative_proof"]==[n])
            rr=[refs[k] for k in names]
            if l=="en": rr.append([URL,tar_name,offset,pin])
            if not occupation: rr.append(chain)
            msg=("German historical profession continues French dentiste, whose -iste is already attested in French; it is not German independent derivation."
                 if occupation else "Latin dentitio continues the first numbered verb dentio, built on dens; the later noun and local readings do not hide the earlier verb."
                 + (" The recorded English tooth-set sense is distinct from teething but continues the same noun." if l=="en" else ""))
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="-iste:professional_suffix" if occupation else "dentio:tooth_emergence_verb",
                stable_model=model,reference=rr,decision_reason=msg,previous_single_formative_blocker_group=group["old_model"],
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len({a["previous_single_formative_blocker_group"] for a in out})!=6:
        raise ValueError("expected six distinct prior archive groups")
    rec=dict(exact_recipient_formations=6,formerly_single_blocker_groups=6,not_independent_validation_or_final_group_closure=True,
        output_sha256=dump(work/(LABEL+".jsonl.gz"),out),production_changed=False)
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","gcide"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.gcide)
