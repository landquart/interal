"""Model-risk cases for the precise French adjective in family judic, never family dic."""
import gzip
import json
from pathlib import Path
import sys
import audit_es_asimil_compound_history_sensitivity as engine

def replay(root,owner,freq,pack):
    engine.LANG="fr"
    engine.FAMILY="et11:family:judic"
    engine.ROWS={"et11:membership:5685":("judiciaire","et11:lexeme:5685","et11:sense:5685")}
    engine.PATHS={
        "Prior independent judgment noun iudicium":"counterfactual:fr:judic:latin-pivot:iudicium",
        "Direct adjectival suffix -arius on judge noun iudex stem iudic-":"counterfactual:fr:judic:latin-adjective:-arius",
        "Prior juridical act verb iudico":"counterfactual:fr:judic:latin-pivot:iudico",
    }
    out=engine.run(root,owner,freq,pack)
    out.pop("historical_primary_references", None)
    out["sources"]={
       "french_original_archival_semantic_bridge":"https://www.dictionnaire-academie.fr/article/A9J0337",
       "french_editorial_internal_formation_variant_iudicium":"https://www.larousse.fr/dictionnaires/francais/judiciaire/45096",
       "french_editorial_internal_formation_variant_iudex":"https://www.littre.org/definition/judiciaire",
       "medieval_latin_record_exact_ancestor_not_first_formative_proof":"https://elexicon.scriptores.pl/en/lemma/IUDICIARIUS",
       "frozen_different_iudico_gloss":"https://fr.wiktionary.org/wiki/judiciaire",
    }
    out["claim"]="The historical French term consistently belongs to the Latin iudiciarius legal adjective in the exact archived reading; the disagreement concerns the first independent formative for the narrower family judic and cannot be resolved by reusing the existing broader family dic binding. The editorial accounts remain distinguished: prior noun iudicium, direct adjectival formation on iudex's oblique stem, or the exact frozen source's verbal route iudico. No actual model or membership changed."
    return out

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(replay(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
