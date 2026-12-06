"""Apply the two exact documented panettone alternatives to separate ranks without DB writes."""
from pathlib import Path
import gzip
import json
import sys
import audit_es_asimil_compound_history_sensitivity as engine

def replay(root,owner,freq,pack):
    out={}
    for lang,num in (("fr",13019),("es",13045),("it",13060)):
        engine.LANG=lang
        engine.FAMILY="et11:family:pan"
        engine.ROWS={f"et11:membership:{num}":("panettone",f"et11:lexeme:{num}",f"et11:sense:{num}")}
        engine.PATHS={
            "Direct Milanese augmentative panattón from pane":f"counterfactual:{lang}:pan:milanese-augmentative:-aton",
            "Historical prior diminutive panetto then augmentative":f"stage643:model:pan:{lang}:italian-pivot:panetto" if lang in ('it','es') else f"counterfactual:{lang}:pan:italian-pivot:panetto",
        }
        lane=engine.run(root,owner,freq,pack)
        lane.pop("historical_primary_references",None)
        out[lang]=lane
    return {"schema":"stage643-panettone-independent-language-sensitivity/1",
            "scenarios":out,"model_changes":0,"membership_changes":0,"global_certifications":0,
            "sources":{"italian_milanese_direct_augmentative":"https://www.treccani.it/vocabolario/panettone/",
                       "spanish_recipient_and_competing_prior_diminutive":"https://www.rae.es/dhle/panetone",
                       "original_milanese_historical_spellings":"https://vocabolario.atliteg.org/lemmario/panettone/10725",
                       "french_lexical_identity_not_formative_proof":"https://www.larousse.fr/dictionnaires/francais/panettone/10910085"},
            "claim":"Same pastry lexical identity, distinct exact member IDs and language frequency intervals. Recipient dictionaries are not interchangeable. Direct Milanese and prior diminutive hypotheses are scenario inputs only. The French folk name gloss is not used as a model."}

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(replay(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
