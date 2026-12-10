"""Generate the combined exact retained and independently routed roster case packet."""
import argparse
import json
from pathlib import Path
import sqlite3

from build_routed import compile as compile_routed
from retained_probe import compute, sha, LOG

p=argparse.ArgumentParser(description=__doc__)
for name in ("original","base","parent","output"):
    p.add_argument(name,type=Path)
a=p.parse_args()
parent=json.loads(a.parent.read_text())
if parent["logical_sha256"]!=LOG or parent["physical_sha256"]!=sha(a.base):
    raise ValueError("D175 input lock")
if sha(a.original)!="79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff":
    raise ValueError("V181 input lock")
c=sqlite3.connect(a.base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
out=compile_routed(a.original)
for b in compute(c):
    projections=b["projections"]
    first=next(iter(projections.values()))
    out.append(dict(model=b["legacy"],events=[dict(revision=v,sha256=h) for v,h in first["owner_seals"]],
        ranks={k:dict(archive_sha256=x["archive_pool_sha256"],opponents_before=x["recorded"],
                      retained=x["recorded"],moved=[]) for k,x in projections.items()}))
a.output.write_text(json.dumps(sorted(out,key=lambda x:x["model"]),sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
