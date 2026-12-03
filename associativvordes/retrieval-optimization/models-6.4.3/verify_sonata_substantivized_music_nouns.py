"""Attest the lexicalized musical noun, not productive feminine verb forms."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK, digest, dump, sql
from reopen_classical_model_chains import E, LS_PIN, LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="sonata-substantivized-music-recipient-nouns"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
SOURCES={
 "en":("48e936b9dba896e552e91ad76e978e389d77ad13756f737a84d3230bfec01df8",
    "https://www.ahdictionary.com/word/search.html?q=sonata",("feminine past participle of sonare","A composition for one or more solo instruments")),
 "de":("56904116ce134fc16e714cfd2b9d18a0d5237ef85fba97832d9aed74b8b0f183",
    "https://www.duden.de/rechtschreibung/Sonate",("italienisch sonata","lateinisch sonare")),
 "fr":("f537bd791e9be0115e99decb0d2040fae704da9973c654fec3bf0107d46b7fb9",
    "https://www.cnrtl.fr/etymologie/sonate",("Empr. à l'ital. sonata","pièce instrumentale","part. passé subst. de sonare")),
 "it":("145f5d72b534ddbe12b70af61d5c6a2be3d4102cf896574b1facffb5d5ac0f0c",
    "https://www.treccani.it/vocabolario/sonata/",("sonata s. f.","In musica, composizione strumentale")),
 "it-base":("6d3b97c6baaed5836145c175a98f1e9b2800b50969dddc1773db855149f8c0b8",
    "https://www.treccani.it/vocabolario/suonare/",("non com. sonare","lat. sŏnare, der. di sŏnus")),
 "ru-riemann":("b7ac7f4ea13e010cfcc7e25b12dd88d1a6d83ab670263da30a51399e6e25d39c",
    "https://ru.wikisource.org/wiki/%D0%9C%D0%A1%D0%A0/%D0%92%D0%A2/%D0%A1%D0%BE%D0%BD%D0%B0%D1%82%D0%B0",
    ("итал. sonata, suonata","от слова suonare","инструментальных пьес")),
}
CASES={
 "10891":("en","sonata","соната, инструментальное сочинение",["en"]),
 "10902":("de","Sonate","соната",["de"]),
 "10916":("fr","sonate","инструментальное сочинение, соната",["fr"]),
 "10930":("es","sonata","соната",[]),
 "10942":("it","sonata","инструментальное произведение, соната",["it","it-base"]),
 "10951":("ru","соната","инструментальная соната",["ru-riemann"]),
}

def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native))!=(MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("fixed archive or dictionary changed")
    refs={k:editorial(k+".html",*s,editors) for k,s in SOURCES.items()}
    lineno=972658
    with gzip.open(spanish_native,"rb") as f:
        line=next(islice(f,lineno-1,lineno))
    e=json.loads(line)
    lp=sha256(line).hexdigest()
    if (lp,e["word"],e["pos"],e["lang_code"],e["etymology_texts"],e["senses"][0]["glosses"])!=(
        "256cbb795ca58de252658d4e65c54710dd708bbfc8101b21b23221cfdc07182a",
        "sonata","noun","es",["Del italiano sonata y este del latín sonāre ('sonar')."],
        ["Composición instrumental de música clásica que consta de varios movimientos."]):
        raise ValueError("exact Spanish musical noun and source clause changed")
    latin,=(m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n44723")
    if not latin.startswith(b'<entryFree key="sono"') or b"to sound" not in latin:
        raise ValueError("classical sonare base no longer exact")
    latinref=[LS_URL,"n44723",sha256(latin).hexdigest()]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,names) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:son",gloss)
                or "sonare" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:son:{l}:latin-pivot:sonare"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and r["scopes_awaiting_current_formative_proof"]==[n])
            seen.add(group["old_model"])
            rr=[refs[k] for k in names]
            if l=="es":
                rr.append(["https://es.wiktionary.org/wiki/sonata",ES_PIN,lineno,lp])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="sonare:classical_denominative_verb",stable_model=model,
                reference=[*rr,refs["fr"],refs["it-base"],latinref],
                decision_reason="The Italian lexicalized instrument-piece noun is a substantivized participle of sonare; the earlier lexical formative is Latin sonare from sonus. This does not treat an unlexicalized feminine inflection or the contrasted cantata as a donor or competitor.",
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len(seen)!=6:raise ValueError("expected six distinct prior archive groups")
    rec=dict(exact_recipient_formations=6,formerly_single_blocker_groups=6,not_independent_validation_or_final_group_closure=True,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
