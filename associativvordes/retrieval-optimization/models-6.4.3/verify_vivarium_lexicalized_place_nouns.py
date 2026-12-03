"""Attest lexical living-place nouns, not the grammatical neuter as a derivative."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK, digest, dump, sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="vivarium-lexicalized-place-recipient-nouns"
SOURCES={
 "en":("739e0e6459bf32a51ddc2a66ea57b60fdf562de8cf1a3099d568d1016d0495e8",
    "https://www.ahdictionary.com/word/search.html?q=vivarium",("Latin vīvārium, from neuter of vīvārius","keeping living animals")),
 "de":("d7c0679c5fa9b38f6ca8034de7d5eeaec373f6c21a210f059b783ec741506a3c",
    "https://www.duden.de/rechtschreibung/Vivarium",("lateinisch vivarium, substantiviertes Neutrum","vivarius")),
 "fr-academie":("f21e76b2d241aa56518ce86ffa337538939a89d49e77a7dde7df272ba83539f4",
    "https://www.dictionnaire-academie.fr/article/A9V1033",("Mot latin","dérivé de vivus","cage à parois transparentes")),
 "it":("c6069e089c7dccedd9c551608ffb8ee8a2fc116007795d58c5e1550ca7ef9e68",
    "https://www.treccani.it/vocabolario/vivaio/",("lat. vivarium, der. di vivus","mantenervi vivi pesci","piante orticole")),
 "ru-gramota-correct":("9f3d893224a7489d09f9a9204f89433ee537e26c5facab757fdefdbf85a1de65",
    "https://gramota.ru/poisk?mode=slovari&query=%D0%B2%D0%B8%D0%B2%D0%B0%D1%80%D0%B8%D0%B9",
    ("латинское vivarium","Помещение для подопытных животных")),
}
CASES={
 "12608":("en","vivarium","виварий","en"),
 "12619":("de","Vivarium","виварий","de"),
 "12628":("fr","vivarium","виварий","fr-academie"),
 "12654":("it","vivaio","питомник","it"),
 "12660":("ru","виварий","помещение для содержания (иногда и разведения) животных, преимущественно лабораторных","ru-gramota-correct"),
}

def run(w,member,lewis,editors):
    if (digest(member),digest(lewis))!=(MEMBER_LOCK,LS_PIN):
        raise ValueError("fixed archive or dictionary changed")
    refs={k:editorial(k+".html",*s,editors) for k,s in SOURCES.items()}
    lat={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in (b"n51220",b"n51221")}
    if (set(lat)!={b"n51220",b"n51221"} or b"v. vivarius, II." not in lat[b"n51220"]
        or b"<etym>vivus</etym>" not in lat[b"n51221"] or b"<etym>" in lat[b"n51220"]
        or "vīvārĭum"!=H.search(lat[b"n51220"])[1].decode()):
        raise ValueError("classical head or numbered cross-reference changed")
    latinref=[LS_URL,[[k.decode(),sha256(lat[k]).hexdigest()] for k in sorted(lat)]]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,name) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:viv",gloss)
                or "vivarium" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:viv:{l}:latin-pivot:vivarius"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and r["scopes_awaiting_current_formative_proof"]==[n])
            seen.add(group["old_model"])
            note="The numbered vivarius -> vivarium lexical history precedes the recipient place noun. A productive neuter inflection is not a new lexical scope."
            if l=="it": note+=" The recorded nursery use is within the publisher's broader vivaio historical entry, not a separately claimed donor."
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="-arius:living_place_ancestral_adjective",stable_model=model,
                reference=[refs[name],refs["de"],latinref],decision_reason=note,
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len(seen)!=5:raise ValueError("expected five entire prior archive groups")
    rec=dict(exact_recipient_formations=5,formerly_single_blocker_groups=5,not_independent_validation_or_final_group_closure=True,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors)
