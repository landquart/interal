"""Adjudicate eight localized leads against named primary lexicographic accounts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from collections import Counter
import gzip,json
from inventory_model_frequency_scopes import dump
NOTES={
 "10608":("serviette","-iette","instrument_or_material","https://www.cnrtl.fr/etymologie/serviette",
          "The exact table-linen noun is derived from servir. The historical diminutive component is -iette in TLFi, not the shorter surface shorthand -ette."),
 "11776":("tenable","-able","possibility","https://www.cnrtl.fr/etymologie/tenable",
          "The archived place capable of defence is the documented oldest tenir formation."),
 "11876":("tendon",None,None,"https://www.cnrtl.fr/etymologie/tendon",
          "For the exact anatomical reading, TLFi explicitly retains a possible independent Greek tenon source modified by tendre."),
 "3784":("dignement","-ment","manner","https://www.cnrtl.fr/definition/dignement",
          "The historically documented ordinary adverb is formed from digne, including the older deserved-according-to-merit reading."),
 "8375":("nutriente","-nte","lexical_adjective","https://dle.rae.es/nutriente",
          "RAE explicitly gives nutrir + -nte and documents a standalone adjective; this is not an automatically promoted verbal inflection."),
 "8376":("nutritivo",None,None,"https://dle.rae.es/nutritivo",
          "RAE confirms the standalone adjective but does not independently establish the claimed earliest Spanish suffix; the localized source alone is insufficient here."),
 "9669":("puriste","-iste","purity_practice","https://www.cnrtl.fr/definition/puriste",
          "TLFi records the exact adjective and the Académie independently relates the older lexeme to pur; the separate -isme formation is not the parent of the older adjective."),
 "9670":("purisme","-isme","practice_or_doctrine","https://www.cnrtl.fr/etymologie/purisme",
          "TLFi gives the direct lexical base pur and -isme. A chronological relationship to puriste does not turn it into a serial derivative."),
}
def run(work):
    d=json.loads((work/"localized-direct-native-first-event-leads-receipt.json").read_text())
    b=gzip.decompress((work/"localized-direct-native-first-event-leads.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=d["output_sha256"]:raise ValueError("localized direct formation cohort drifted")
    out=[];holds=[]
    for s in map(json.loads,b.splitlines()):
        i=s["archive_id"].split(":")[-1]
        w,c,func,source,reason=NOTES[i]
        if w!=s["word"]:raise ValueError("review attached to different name")
        row={**s,"reference":source,"decision_reason":reason}
        if c is None:holds.append(row);continue
        if c!=s["first_documented_component"] and w!="serviette":raise ValueError("unrecorded scope correction")
        f=s["family"].split(":")[-1];l=s["language"]
        out.append({**row,"first_component":c,"stable_model":f"stage643:model:{f}:{l}:native-suffix:{func}:{c}",
                    "no_frequency_allocation_from_morphology":True})
    if len(out)+len(holds)!=len(NOTES):raise ValueError("lost reviewed case")
    r=dict(reviewed=8,proven=len(out),held=len(holds),corrected_surface_component_count=1,
        output_sha256=dump(work/"reviewed-localized-direct-native-formations.jsonl.gz",out),
        hold_sha256=dump(work/"held-localized-direct-native-formations.jsonl.gz",holds),
        automatically_scored=False,production_changed=False)
    (work/"reviewed-localized-direct-native-formations-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)
