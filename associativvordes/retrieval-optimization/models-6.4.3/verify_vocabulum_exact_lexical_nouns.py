"""Attest the ancient vocabulum model, retaining each descendant's immediate history."""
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

LABEL="vocabulum-naming-and-vocabulary-recipient-nouns"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
SOURCES={
 "en":("aa2048045d76eade74f9236f4c689c1c4ee4dc6f397f5d2d2a788a6c7743dd3f",
    "https://www.ahdictionary.com/word/search.html?q=vocabulary",("French vocabulaire, from Old French","Medieval Latin vocābulārium","all the words of a language")),
 "de":("39a45448e88ed174e90f0d764e76f4963cb1bb39a6d7f08bcf18d2afaa160152",
    "https://www.duden.de/rechtschreibung/Vokabular",("mittellateinisch vocabularium, zu lateinisch vocabulum","Wortschatz")),
 "de-vokabel":("1bb23040f1b20797265693e022d32b7e43ecc0b7f29176ca36dc32437a12515a",
    "https://www.duden.de/rechtschreibung/Vokabel",("lateinisch vocabulum","Nomen, Substantiv, zu: vocare = rufen, nennen")),
 "fr":("852335795de7a799cf9f44d4b84018e88a512efd693bc372ee6987086c3c0008",
    "https://www.cnrtl.fr/etymologie/vocabulaire",("ensemble de mots","lat. médiév. vocabularium","dér. du class. vocabulum")),
 "it":("fd922b6818be572c00f50b53903b96ee56bb2e1a523581a9dcdfae91329af3eb",
    "https://www.treccani.it/vocabolario/vocabolario/",("lat. mediev. vocabularius o vocabularium","der. di vocabŭlum","complesso dei vocaboli")),
 "es":("12f2f21902d6ae96053bd9138d527dc698fdffae9b057ea63062950c9dd05833",
    "https://lalengua.es/d/academia-1884/vocabulario",("Del lat. vocabülum","Conjunto de las palabras de un idioma")),
}
CASES={
 "12678":("en","vocabulary","словарный запас",["en","fr"],"medieval vocabularium through French"),
 "12692":("de","Vokabular","словарь, словарный запас",["de"],"medieval vocabularium, not the direct singular word"),
 "12693":("de","Vokabel","слово",["de-vokabel"],"classical vocabulum as immediate lexical head"),
 "12708":("fr","vocabulaire","словарный запас",["fr"],"medieval vocabularium"),
 "12725":("es","vocabulario","словарный запас",["es"],"classical vocabulum shared; dictionary variants disagree on immediate derivation"),
 "12743":("it","vocabolario","словарный запас",["it"],"medieval vocabularius or vocabularium"),
}

def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native))!=(MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("fixed archive or dictionary changed")
    refs={k:editorial(k+".html",*s,editors) for k,s in SOURCES.items()}
    lineno=49547
    with gzip.open(spanish_native,"rb") as f:
        line=next(islice(f,lineno-1,lineno))
    e=json.loads(line);lp=sha256(line).hexdigest()
    if (lp,e["word"],e["pos"],e["lang_code"],e["etymology_texts"],e["senses"][0]["glosses"])!=(
        "cd59956baf16d5e6213ad05a0089f4feed419402649d6681c50fe380b2095efd",
        "vocabulario","noun","es",["Del latín vocabulum (vocabŭlum, 'vocablo') y el sufijo -ario"],
        ["Conjunto de palabras empleadas en una lengua."]):
        raise ValueError("exact Spanish vocabulary noun changed")
    la,=(m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n51245")
    if H.search(la)[1].decode()!="vŏcābŭlum" or b"an appellation" not in la:
        raise ValueError("exact classical lexical noun changed")
    latinref=[LS_URL,"n51245",sha256(la).hexdigest()]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    by_scope={i:r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
              for i in r["scopes_awaiting_current_formative_proof"]}
    out=[]; seen={}
    with sql(member) as conn:
        for i,(l,word,gloss,names,immediate) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='noun' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:voc",gloss)
                or "vocabulum" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:voc:{l}:latin-pivot:vocabulum"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group=by_scope[n]
            seen[group["old_model"]]=group["scopes_awaiting_current_formative_proof"]
            rr=[refs[k] for k in names]
            if l=="es":
                rr.append(["https://es.wiktionary.org/wiki/vocabulario",ES_PIN,lineno,lp])
                rr.append(["https://dle.rae.es/vocabulario","DLE 24, etymology and sense 1a: medieval vocabularium from classical vocabulum"])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="noun",
                first_component="-bulum:classical_naming_noun",stable_model=model,
                reference=[*rr,refs["de-vokabel"],latinref],documented_immediate_route=immediate,
                decision_reason="The first lexical naming noun vocabulum derives from vocare and precedes vocabulary-list formations. Original German word and vocabulary senses remain distinct archival lexemes under the same earlier model; no frequency is shared.",
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len(seen)!=5 or {i for ids in seen.values() for i in ids}!={x["archive_id"] for x in out}:
        raise ValueError("expected five entire prior archive groups, including the two German readings")
    rec=dict(exact_recipient_formations=6,formerly_first_blocker_groups=5,not_independent_validation_or_final_group_closure=True,
        held_ru_vokabulyar="Exact Russian immediate lexical history not established by the available source.",
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
