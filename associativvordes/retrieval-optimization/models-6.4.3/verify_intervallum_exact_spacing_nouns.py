"""Attest the Latin inter-vallum noun without importing an adjacent sense's etymon."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK, digest, dump, sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="intervallum-classical-spacing-recipient-nouns"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
SOURCES={
 "de":("786cfa34a8f8d1c963d53259e4596b8cbc1c878995b5ea7ba011d9a3da82be6c",
    "https://www.duden.de/rechtschreibung/Intervall",("lateinisch intervallum","zeitlicher Zwischenraum")),
 "fr":("38e87bfa82c497f32fa21ef2744093287c443e3d2f1c29fdb69f134db66b9b21",
    "https://www.cnrtl.fr/etymologie/intervalle",("Empr. au lat. intervallum","distance d'un objet à un autre")),
 "it":("18f19b3ae63d1906384a408c8e81ef62456232028e902e1110b67fce685e6769",
    "https://www.treccani.it/vocabolario/intervallo/",("dal lat. intervallum","spazio, la distanza","comp. di inter")),
 "ru":("e74420fbfaf7c68595b329f038950850add07ebf887f06b7aac49cc8d22c4901",
    "https://lexicography.online/etymology/vasmer/%D0%B8/%D0%B8%D0%BD%D1%82%D0%B5%D1%80%D0%B2%D0%B0%D0%BB",
    ("«промежуток»","Через нем. Intervall")),
 "ru-shan":("1f7409a9a75ec5d78af9f5195d827f5530e3c74399951412a2c989d388c2e2cf",
    "https://lexicography.online/etymology/shansky/%D0%B8/%D0%B8%D0%BD%D1%82%D0%B5%D1%80%D0%B2%D0%B0%D0%BB",
    ("intervall < лат. intervallum","сращение inter")),
}
CASES={
 "371":("de","Intervall","промежуток",["de"]),
 "389":("fr","intervalle","промежуток",["fr"]),
 "413":("es","intervalo","расстояние или промежуток",[]),
 "434":("it","intervallo","промежуток",["it"]),
 "449":("ru","интервал","книжн. расстояние, пространство между объектами",["ru","ru-shan","de"]),
}

def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native))!=(MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("fixed archive or dictionary changed")
    refs={k:editorial(k+".html",*s,editors) for k,s in SOURCES.items()}
    lineno=80504
    with gzip.open(spanish_native,"rb") as f:
        line=next(islice(f,lineno-1,lineno))
    e=json.loads(line);lp=sha256(line).hexdigest()
    if (lp,e["word"],e["pos"],e["lang_code"],e["etymology_texts"],e["senses"][0]["glosses"])!=(
        "0fb8ce6e43a5d2dd316375028b81fce5e01f903ae3b8fd09a38bb65bba9fe057",
        "intervalo","noun","es",["Del latín intervallum"],["Espacio o distancia que hay de un tiempo a otro o de un lugar a otro."]):
        raise ValueError("exact Spanish distance noun and source clause changed")
    la,=(m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n24506")
    own,comparison=la.split(b'<sense level="1" n="inter-vectus,"',1)
    if H.search(own)[1]!=b"inter-vallum" or b"space between two palisades" not in own or b"<etym>veho</etym>" not in comparison or b"<etym>veho</etym>" in own:
        raise ValueError("lexical entry boundaries or adjacent documentary comparison changed")
    latinref=[LS_URL,"n24506",sha256(la).hexdigest(),"printed inter-vallum; no borrowing authority from adjacent inter-vectus"]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,names) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:inter",gloss)
                or "intervallum" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:inter:{l}:latin-pivot:intervallum"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and r["scopes_awaiting_current_formative_proof"]==[n])
            seen.add(group["old_model"])
            rr=[refs[k] for k in names]
            if l=="es":
                rr.append(["https://es.wiktionary.org/wiki/intervalo",ES_PIN,lineno,lp])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="vall-:classical_spacing_compound",stable_model=model,
                reference=[*rr,refs["it"],latinref],
                decision_reason="The attested lexical spacing noun continues Latin inter plus the vall- fence/stake stem. The adjacent inter-vectus and its veho do not belong to this noun. No later musical sense is substituted for the archived spatial or general interval reading.",
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len(seen)!=5:raise ValueError("expected five distinct prior archive groups")
    rec=dict(exact_recipient_formations=5,formerly_single_blocker_groups=5,not_independent_validation_or_final_group_closure=True,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
