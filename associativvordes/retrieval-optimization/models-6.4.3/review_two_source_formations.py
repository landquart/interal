"""Record exact named first-component evidence from corroborated archive routes."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump

# Two source matches do not excuse competing history or unknown exact senses.
P={
 ("fr","incertain"):("in-","Independent negative prefix; same component in the earlier exact French adjective decision.", "https://www.cnrtl.fr/definition/incertain"),
 ("fr","dentier"):("-ier","TLFi locates the prosthetic and older noun readings under dent + -ier.", "https://www.cnrtl.fr/etymologie/dentier"),
 ("fr","dentiste"):("-iste","TLFi names dent + -iste. This occupational formation is not the dentier model.", "https://www.cnrtl.fr/etymologie/dentiste"),
 ("fr","coexister"):("co-","Co- is a separately documented prefix to exister, the verified present base of the exact coexistence verb.", None),
 ("fr","ferrique"):("-ique","The explicit adjective is built from fer + -ique, matching the metal base, not a surface ending shared with unrelated items.", None),
 ("fr","mesurable"):("-able","The exact measurable adjective cites mesurer + -able; no reading transfer to the different measuring noun.",None),
 ("fr","mesurage"):("-age","The exact measuring action noun uses mesurer + -age, unlike the verbal ability adjective.",None),
 ("fr","nombreux"):("-eux","TLFi treats the Latin numerosus form as a comparison, while the attested French route is nombre + -eux.", "https://www.cnrtl.fr/etymologie/nombreux"),
 ("fr","soliste"):("-iste","Solo + musician-agent -iste for the exact solo performer, not an unscoped inference from -iste spelling.", "https://www.cnrtl.fr/definition/soliste"),
 ("fr","tendance"):("-ance","TLFi explicitly documents tendre + -ance.", "https://www.cnrtl.fr/etymologie/tendance"),
 ("it","degnamente"):("-mente","The manner gloss explicitly concerns the quality of degno and the actual direct adverbial formation.",None),
 ("it","dentista"):("-ista","Treccani names dente as source and defines the exact dental profession term.", "https://www.treccani.it/vocabolario/dentista/"),
}
O={
 ("fr","recourir"):"The earlier exact 'run again' scope used re-. This broader article has three readings; preserve the existing one but do not apply it to every sense.",
 ("fr","endormir"):"Two lexical readings share the current structural hint, but the historical first step and exact archive gloss need a more specific reading locator.",
 ("fr","survenir"):"The source has multiple readings and historic supervenire. An attested current prefix is not in itself a stable binding of the exact archive scope.",
 ("it","dentatura"):"Treccani establishes dente as a source but has several readings. The exact archived dental row has not yet been independently distinguished from the mechanical formation.",
 ("it","misurazione"):"General measurement and procedural measurement are both recorded; avoid substituting one as the exact older reading merely on a matching derivative template.",
 ("ru","текстовый"):"The modern text adjective has a clear current suffix. The prior first formation in historic textus/the lexical noun remains necessary before assigning -овый to the older tex family.",
}

def run(work):
    raw=gzip.decompress((work/"corroborated-archive-formations.jsonl.gz").read_bytes())
    pin=json.loads((work/"corroborated-archive-formations-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["sha256"]:raise ValueError("wrong double-source evidence")
    out=[]
    for r in map(json.loads,raw.splitlines()):
        if not r["raw_independent_morphology"]:continue
        k=r["language"],r["word"]
        if k in P:
            comp,why,ref=P[k]
            if len(r["structural_proof"]["target_lexical_slots"])!=1:raise ValueError("proof for exactly one reading was expected")
            tag="documented_first_component_on_exact_archival_scope"
        else:
            comp,why,ref,tag=None,O[k],None,"historical_step_or_lexical_scope_open"
        out.append({**r,"first_component":comp,"editorial_reason":why,"dictionary_reference":ref,
                    "model_status":tag,"model_pool_closed":False,"final_lexeme_representative":None})
    if {(x["language"],x["word"]) for x in out}!=set(P)|set(O):raise ValueError("an exact review was lost")
    receipt={"exact_scopes":len(out),"states":dict(Counter(r["model_status"] for r in out)),
             "sha256":dump(work/"reviewed-corroborated-formations-18.jsonl.gz",out),"production_changed":False}
    (work/"reviewed-corroborated-formations-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
