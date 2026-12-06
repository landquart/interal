"""Model-risk cases for the exact French explanatory verb in family inter."""
import gzip
import json
from pathlib import Path
import sys
import audit_es_asimil_compound_history_sensitivity as engine


def replay(root,owner,freq,pack):
    engine.LANG="fr"
    engine.FAMILY="et11:family:inter"
    engine.ROWS={"et11:membership:387":("interpréter","et11:lexeme:387","et11:sense:387")}
    engine.PATHS={
        "Prior independent intermediary noun interpres, with reconstructed crossing element":"counterfactual:fr:inter:latin-pivot:interpres",
        "Compounded interpretation verb first with a proposed pretium element":"counterfactual:fr:inter:historical-compound:pretium",
    }
    out=engine.run(root,owner,freq,pack)
    out.pop("historical_primary_references", None)
    out["sources"]={
       "french_exact_archival_semantic_bridge":"https://www.dictionnaire-academie.fr/article/A9I1760",
       "latin_attestations":"https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?dictionary=ls&inputType=lemma&language=lat&outputFormat=html&outputType=dictFull&query=interpres",
       "documented_historical_analysis_de_vaan_p307":"https://www.latinissime.com/_files/ugd/3db870_ccb46b29c69543d7b99f17d01e8cc782.pdf#page=319",
    }
    out["claim"]="Académie confirms the exact French explanatory verb (Académie sense 2 and its legal subsense, not sense 1 translation) is borrowed from Latin interpretari. De Vaan p. 307 gives interpretari as a derivative of interpres and supports Nussbaum's reconstructed crossing element; he also discusses and objects to Walde-Hofmann's reverse derivation via pretium. Scenarios represent documented first-element routes of unequal strength, not independent present-day words or confirmed bindings. The already-known donor and archive membership remain untouched."
    return out

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(replay(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
