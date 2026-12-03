"""Attest the Latin measure/moderation adjective, not a later diminutive branch."""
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

LABEL="modestus-exact-measure-adjective-recipients"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
CASES={
 "7621":("en","modest","скромный","en-mod.html",
    "536ef60c9fb9ef795bcd0656081cab66bb3db4bd72a71adef3016d45c154dec8",
    "https://www.ahdictionary.com/word/search.html?q=modest",("Latin modestus","moderate estimation of one's own abilities")),
 "7650":("fr","modeste","modest, humble","fr-mod.html",
    "6f67c2ed18a994e995070bf061d2b63c45725e31dcef8930a98f5914e3b475fd",
    "https://www.cnrtl.fr/etymologie/modeste",("Empr. au lat. modestus","humble, exempt de vanité")),
 "7664":("es","modesto","скромный","es-mod.html",
    "abda59f031c7a689a0cc755b0cf018fa3bb12ca8b0d9e78836f19bc4e678cbd1",
    "https://lalengua.es/d/academia-1884/modesto",("Del lat. modestus","templado y moderado")),
 "7678":("it","modesto","скромный","it-mod.html",
    "ae2e0b6bc255936f7333c18680a706fa8f23d730908e98a0494aa7268be006a1",
    "https://www.treccani.it/vocabolario/modesto/",("dal lat. modestus, der. di modus","vanitoso o presuntuoso")),
}
def run(w,member,lewis,editors,spanish_native):
    if (digest(member),digest(lewis),digest(spanish_native))!=(MEMBER_LOCK,LS_PIN,ES_PIN):
        raise ValueError("fixed archive or dictionary changed")
    latin,=(m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n29370")
    if H.search(latin)[1].decode()!="mŏdestus" or b"<etym>modus</etym>" not in latin or b"keeping due measure" not in latin:
        raise ValueError("original modality parent changed")
    linn=953134
    with gzip.open(spanish_native,"rb") as f: line=next(islice(f,linn-1,linn))
    lp=sha256(line).hexdigest();e=json.loads(line)
    if (lp,e["word"],e["pos"],e["etymology_texts"],e["senses"][0]["glosses"])!=(
        "2092c2d093a22a2ded518ad0fbbeb9e42da87eda79d7224cc4160b45dc3d54b9","modesto","adj",["Del latín modestus."],["Que tiene modestia."]):
        raise ValueError("Spanish exact humble reading changed")
    latinref=[LS_URL,"n29370",sha256(latin).hexdigest()]
    arc=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    out=[]; seen=set()
    with sql(member) as conn:
        for i,(l,word,gloss,*src) in CASES.items():
            n="et11:membership:"+i
            a=arc[n]
            data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id=? AND pos='adj' AND archive_status='confirmed'",(i,)).fetchall()
            d=json.loads(data[0])
            if ((a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=(l,word,gloss,"et11:family:mod",gloss)
                or "modestus" not in d["formal_chain"] or a["authority"]!="exact_confirmed_archive_scope" or a["role"]=="base"
                or a.get("owner_derivative_rank_exclusion")):
                raise ValueError("exact formative scope drift: "+n)
            model=f"stage643:model:mod:{l}:latin-pivot:modestus"
            if a["documented_model"] not in (None,model): raise ValueError("would displace verified model")
            group,=(r for r in old.values() if r["first_actual_blocker"]=="earliest_model_documentation_needed"
                    and r["scopes_awaiting_current_formative_proof"]==[n])
            seen.add(group["old_model"])
            rr=[editorial(*src,editors)]
            if l=="es":rr.append(["https://es.wiktionary.org/wiki/modesto",ES_PIN,linn,lp])
            out.append(dict(archive_id=n,language=l,word=word,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="adj",
                first_component="modestus:measure_adjective",stable_model=model,reference=[*rr,latinref],
                decision_reason="The humble/tempered lexical adjective continues classical modestus from modus, not the separately documented modulus diminutive or the archive-external magnitude readings.",
                previous_single_formative_blocker_group=group["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False))
    if len(seen)!=4:raise ValueError("expected four entire prior archive groups")
    rec=dict(exact_recipient_formations=4,formerly_single_blocker_groups=4,not_independent_validation_or_final_group_closure=True,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out),production_changed=False)
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
