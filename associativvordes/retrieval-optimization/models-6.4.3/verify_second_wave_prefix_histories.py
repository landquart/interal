"""Confirm independent root-prefix events only from scoped current and historical evidence."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load

T="https://www.treccani.it/vocabolario/"
F="https://www.cnrtl.fr/etymologie/"
M="https://www.merriam-webster.com/dictionary/"
# Each archive ID binds an exact archived meaning. Allomorphs are tied to the
# attested component and function, never to a spelling stripped from the head.
PROOFS={
 "10010":("incorretto","negative","in","in",["correct"],[T+"incorretto/"],"Treccani explicitly derives from the negative prefix and corretto."),
 "10828":("insoluble","negative","in","in",["cannot","dissolved"],[M+"insoluble"],"The historical donor is insolubilis in the dissolvability sense, with independent negative in-."),
 "11313":("reconstruire","again","re","re",["Construire à nouveau"],[F+"reconstruire"],"TLFi derives from construire with iterative re-; the literal rebuilding sense is dated separately."),
 "11316":("infrastructure","under","infra","infra",["base nécessaire"],[F+"infrastructure"],"TLFi explicitly combines infra- and structure and documents the figurative foundational sense included in the archived reading."),
 "11346":("ricostruzione","again","ri","ri",["reconstruction"],[T+"ricostruzione/",T+"ricostruire/"],"Treccani expressly derives from ricostruire; the noun inherits the independently documented iterative prefix of the verb."),
 "11347":("ricostruire","again","ri","ri",["costruire di nuovo"],[T+"ricostruire/"],"Treccani states a local ri- plus costruire origin; late Latin reconstruere is a comparison, not the editor's named donor."),
 "11350":("infrastruttura","under","infra","infra",["Infrastructure"],[T+"infrastruttura/"],"Treccani expressly combines infra- and struttura, with the supporting base sense."),
 "11431":("intangible","negative","in","in",["Incapable","senses"],[M+"intangible"],"Both donor routes in Merriam-Webster converge on intangibilis, whose first independent root prefix is negative in-."),
 "11477":("intangibile","negative","in","in",["échappe au toucher"],[T+"intangibile/"],"Treccani explicitly states the negative in- and Latin tangere, with tangibile as the model, not a second root model."),
 "12284":("redistribuzione","again","ri","re",["variante di ridistribuzione"],[T+"ridistribuzione/",T+"ridistribuire/"],"Explicitly the less common orthographic variant, descending from a verb in independently documented iterative ri-. Variant is not a second model or a second counted lexeme."),
 "8530":("straordinario","outside","extra","stra",["extraordinary"],[T+"straordinario/"],"Treccani identifies the direct Latin extraordinarius with explicit extra plus ordo; surface stra- is kept as a historically reduced spelling."),
 "9954":("incorrect","negative","in","in",["Not correct","erroneous"],[M+"incorrect"],"Middle French or direct Latin routes both reach independently prefixed Latin incorrectus."),
}
def run(w):
    archive={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    paths={p["archive_id"]:p for p in load(w,"prefix-current-archive-review-witnesses62","output_sha256")
           if p["reason"]=="prefix_scope_requires_separate_earliest_formation_analysis"}
    reviewed=[];pending=[];by=Counter()
    for k,path in sorted(paths.items()):
        a,b=archive[k],archive[path["source"]]
        if any(q["authority"]!="exact_confirmed_archive_scope" for q in (a,b)) or a["family"]!=b["family"] or a["language"]!=b["language"]:
            raise ValueError("historical route leaves an exact confirmed family")
        i=k.rsplit(":",1)[1]
        if i not in PROOFS:
            pending.append(dict(scope=k,word=a["word"],state="source_role_or_exact_archival_sense_not_yet_reconciled"))
            continue
        word,kind,prefix,surface,gloss,urls,why=PROOFS[i]
        f,l=a["family"].split(":")[-1],a["language"]
        m=f"stage643:model:{f}:{l}:prefix:{kind}:{prefix}"
        if a["word"]!=word or not all(x in a["gloss"] for x in gloss) or not b["documented_model"] or a["documented_model"] not in (None,m):
            raise ValueError(("stable history or reading changed",k))
        # A spelling variant retains the word's membership and lexical links but
        # is not added to experimental ranking as a separate lexeme. Only record
        # an evidence note pending explicit identity reconciliation.
        if i=="12284":
            pending.append(dict(scope=k,word=word,state="attested_spelling_variant_same_model_pending_exact_lexeme_identity",reference=urls,reason=why))
            continue
        reviewed.append(dict(archive_id=k,word=word,language=l,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
            stable_model=m,first_component=prefix+"-",surface_prefix=surface+"-",reference=urls,decision_reason=why,
            lexical_reading_anchor=b["scope"],anchor_is_not_necessarily_direct_historical_donor=True,
            membership_unchanged=True,frequency_transferred=False,model_pool_closed=False,production_changed=False))
        by[l]+=1
    if len(paths)!=32 or len(reviewed)!=len(PROOFS)-1:
        raise ValueError("review coverage does not match frozen exact frontier")
    r=dict(archived_prefix_frontier=len(paths),confirmed_distinct_scope_histories=len(reviewed),by_language=dict(by),non_admitted_history_or_alias_notes=pending,
           production_changed=False,output_sha256=dump(w/"verified-second-wave-independent-prefix-histories.jsonl.gz",reviewed))
    (w/"verified-second-wave-independent-prefix-histories-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser();p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
