"""Finite two-sense alternate analysis for the graphic-arts noun only."""
import gzip
import json
from pathlib import Path
import sys
import audit_es_asimil_compound_history_sensitivity as engine

def run(root,owner,freq,pack):
    engine.LANG="es"
    engine.FAMILY="et11:family:regul"
    exact_lexeme="s642:lexeme:e865626fd0917a8af5356aba1509b4d5e6bcb44cb42bf34c04bec2af8e4a9295"
    engine.ROWS={f"s642:membership:{k}":("reglaje",exact_lexeme,None) for k in (
      "22bd08356114c4277996be179052f59876158ccdf68bcb0a15b2684d3ccb36d8",
      "e3b1d8692149ef7390123322aab859d394f37ad361694a95e3bac789ba923293")}
    engine.PATHS={
        "Spanish direct nominal derivative of regla by -aje":"counterfactual:es:regul:native-suffix:-aje",
        "Spanish reglar, continued from Latin regulare, then nominal -aje":"stage643:model:regul:es:latin-pivot:regulo",
        "French réglage, previously from denominal régler, then borrowing":"stage643:model:regul:es:french-pivot:regler",
    }
    out=engine.run(root,owner,freq,pack)
    assert len({x["lexeme"] for x in out["identity"]})==1 and len({x["sense"] for x in out["identity"]})==2
    out["sources"]={
       "spanish_earliest_located_primary_dictionary_1846_p1487":"https://lalengua.es/palabra/reglaje",
       "spanish_Barcia_1872_print_p148":"https://www.bibliotecadigitaldeandalucia.es/catalogo/i18n/catalogo_imagenes/imagen_id.do?idImagen=10682717#page=151",
       "spanish_current_academy_exact_two_paper_senses":"https://dle.rae.es/reglaje",
       "spanish_current_academy_exact_verb":"https://dle.rae.es/reglar",
       "french_1508_exact_action_prior_attestation":"https://www.cnrtl.fr/etymologie/r%C3%A9glage",
       "french_1288_exact_base_verb_attestation":"https://www.cnrtl.fr/etymologie/r%C3%A9gler",
    }
    out["claim"]="The current Spanish Academy assigns the graphic operation and its result to a single definition branch and both are the same fixed lexical ID. Historic Spanish Echegaray analyzes the paper sense via reglar while citing prior French réglage; same-sense French priority does not, by itself, prove a borrowing. Direct noun formation remains the frozen but unscoped alternative. The mechanics decision and distinct regional sense were not included in this counterfactual. No current canonical model or membership changed."
    return out

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(run(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
