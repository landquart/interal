"""Read-only French and Spanish sensitivity to the exact 1937 scientific naming."""
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import audit_es_asimil_compound_history_sensitivity as engine

CASES = {"fr": ("ferritine", 4128), "es": ("ferritina", 4136)}
SOURCES = {
    "french_1937_original_article_catalogue": "https://ndlsearch.ndl.go.jp/en/books/R100000136-I1570009749546478720",
    "early_1942_primary_article": "https://doi.org/10.1126/science.95.2469.439",
    "open_transcription_of_1942_publisher_summary": "https://openalex.org/W2060563924",
    "schmiedeberg_original_print_catalogue": "https://ci.nii.ac.jp/ncid/BA83200598",
    "fr_exact_medical_gloss": "https://www.academie-medecine.fr/le-dictionnaire/index.php?q=ferritine",
    "es_exact_medical_gloss_and_naming": "https://www.cun.es/diccionario-medico/terminos/ferritina",
    "es_alternative_lexicographic_segmentation": "https://iedra.es/palabras/ferritina",
}

def replay(task):
    language, args = task
    word, ident = CASES[language]
    engine.LANG = language
    engine.FAMILY = "et11:family:ferr"
    engine.ROWS = {f"et11:membership:{ident}":
                   (word, f"et11:lexeme:{ident}", f"et11:sense:{ident}")}
    engine.PATHS = {
        "Scientific renaming after earlier independent German Ferratin":
            f"counterfactual:{language}:ferr:german-scientific-pivot:Ferratin",
        "Learned adjectival basis ferratus plus substance suffix":
            f"stage643:model:ferr:{language}:latin-pivot:ferratus",
        "Direct technical suffix on ferrum instead of using an independent lexical base":
            f"counterfactual:{language}:ferr:technical-suffix:-itina",
    }
    result = engine.run(*args)
    result["claim"] = (
        "In 1942 Granick and Michaelis explicitly say Laufberger named the new substance "
        "in reference to Schmiedeberg's earlier Ferratin while distinguishing them. "
        "The 1937 French article title fixes the recipient form and the Spanish medical "
        "dictionary independently distinguishes the preparations. This favors a naming "
        "analogy over direct composition from the mineral name ferrite, but does not "
        "prove whether the first significant formative is the older lexical base, "
        "an earlier suffix inside that base, or synchronically attached to a learned stem. "
        "The German 1890s title affirms the older lexeme but provides no etymology by itself. "
        "Spanish ultimate adjectival segmentation and immediate naming analogy are not "
        "necessarily incompatible. The original 1937 full wording has not been inspected. "
        "No membership, resolved model, actual A, or incumbent record has been altered."
    )
    result["historical_primary_references"] = SOURCES
    assert all(not model["global_certified"] for rows in result["scenario_outcomes"].values()
               for model in rows.values())
    return language, result

if __name__ == "__main__":
    root, owner, freq, pack, out = map(Path, sys.argv[1:])
    with ProcessPoolExecutor(2) as pool:
        report = dict(pool.map(replay, [(lang, (root, owner, freq, pack)) for lang in CASES]))
    out.write_bytes(gzip.compress((json.dumps(report, ensure_ascii=False, sort_keys=True,
                                              indent=2) + "\n").encode(), mtime=0))
