from copy import deepcopy
from pathlib import Path
import sys
from compile import compile,load_excerpt,ro,need

with ro(Path(sys.argv[1])) as db:
    p=load_excerpt(Path(sys.argv[2]))
    base=compile(db,p)
    need(len(base["models"])==8,"wrong roster")
    def reject(cause, src):
        try: compile(db,src)
        except (ValueError, KeyError):print("PASS guarded rejection:",cause)
        else:raise ValueError("invalid input accepted: "+cause)
    a=deepcopy(p);del a["en","directly"];reject("missing archived opponent",a)
    b=deepcopy(p);b["en","undirect"]["original_caps"]=[];reject("unfounded zero from missing lemma",b)
    d=deepcopy(p);d["en","directly"]["F_upper"]=100;reject("disagreeing stored source cap",d)
    e=deepcopy(p); k=next(iter(e["de","Konterrevolution"]["observations"]));e["de","Konterrevolution"]["observations"][k]["variant_rows"]=[];reject("unproven normalized spelling",e)
