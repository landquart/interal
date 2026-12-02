"""Verify first formation against the entire inherited chain, not shorthand equivalence."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump

RULES={
 "curate":("corrected_intermediate_lexicalization","curatus_nominalization",
           "The exact assistant-priest noun is borrowed from Medieval Latin cūrātus, a substantivized passive participle. The modern cure + -ate equivalence is not the documented formation of that noun.",
           "https://www.merriam-webster.com/dictionary/curate"),
 "flexibility":("corrected_intermediate_lexicalization","-ibil(is)",
           "The directed trace is flectere → flexibilis → flexibilitas → flexibilité → flexibility. -itas/English -ity is later than -ibilis; do not split flexible and flexibility solely because of -ibility.",
           "https://www.merriam-webster.com/dictionary/flexibility"),
 "negation":("corrected_intermediate_lexicalization","-atio",
           "The historical link is Latin negatio through French, not a new English derivation from negate. The lexical action-noun formation is the first significant form after the negare stem.",
           "https://www.merriam-webster.com/dictionary/negation"),
 "reflex":("validated_exact_model_component","re-",
           "Late Latin reflexus is the past participle of reflectere. The exact adjective means bent/turned back and the independent re- prefix survives. Neither the other POS nor photography reading is transferred.",
           None),
 "scribble":("competing_historical_models_open",None,
           "The sources permit the Middle English scriben + -le route and a Latin scribill- route. First significant component equivalence has not been established for this exact verb.",
           "https://www.merriam-webster.com/dictionary/scribble"),
 "textbook":("modern_compound_bound_earlier_root_chain_open",None,
           "Book is the explicit direct component of modern text + book. That does not settle whether the historical lexical formation of text intervenes first after the normative tex element.",
           None),
 "incertain":("validated_exact_model_component","in-",
           "The exact uncertain adjective preserves the independent negative in- before certain.",None),
 "pressentir":("validated_exact_model_component","pré-",
           "The premonition verb documents an independent anticipatory prefix before sentir.",None),
 "recourir":("validated_exact_model_component","re-",
           "Only running/racing again has been bound here. The source identifies repetition re- before courir; the unrelated use/resource readings have no transferred model decision.",None),
 "serveur":("validated_exact_model_component","-eur:agent",
           "The French waiter noun is the documented agent formation from servir; keep the agent component as a function-scoped suffix, not any -eur word.",None),
 "soliste":("validated_exact_model_component","-iste",
           "The exact musician/person noun has the documented solo + -iste pathway, not a suffix-only heuristic.",None),
 "valable":("validated_exact_model_component","-able",
           "The French adjective valid/acceptable documents valoir plus -able; this exact reading and base determine the model.",None),
 "misurabile":("validated_exact_model_component","-abile",
           "Treccani verifies direct Italian misurare, mentioning Late Latin mensurabilis only as a comparison. The precise measurable adjective is reviewed, not the mathematical gloss as a separate scope.",
           "https://www.treccani.it/vocabolario/misurabile/"),
}

def run(work):
    b=gzip.decompress((work/"archive-first-model-formations.jsonl.gz").read_bytes())
    p=json.loads((work/"archive-first-formation-receipt.json").read_text())
    if sha256(b).hexdigest()!=p["documented_routes_sha256"]:raise ValueError("wrong scoped model proof")
    result=[]
    for r in map(json.loads,b.splitlines()):
        state,comp,reason,link=RULES[r["word"]]
        result.append({**r,"review_status":state,"first_documented_component":comp,"corrected_explanation":reason,
                       "additional_named_source":link,"historical_formation_not_surface_suffix":True,
                       "pool_closed":False,"representative_selected":False})
    if {r["word"] for r in result}!=set(RULES) or len(result)!=13:raise ValueError("missing exact reviews")
    rec={"documentary_scopes":len(result),"decision_counts":dict(Counter(r["review_status"] for r in result)),
         "output_sha256":dump(work/"reviewed-first-model-formations-13.jsonl.gz",result),"production_changed":False}
    (work/"reviewed-first-model-formations-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
