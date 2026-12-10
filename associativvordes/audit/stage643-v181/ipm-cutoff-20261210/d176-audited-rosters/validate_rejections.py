"""Verify loss of exact candidate or documentary proof causes rejection."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
import sqlite3

from apply_audited import compute

p=ArgumentParser(description=__doc__)
p.add_argument("base",type=Path);p.add_argument("proof",type=Path);a=p.parse_args()
c=sqlite3.connect(a.base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
rows=json.loads(a.proof.read_text())
r=next(x for x in rows if x["model"]=="stage643:model:tag:en:prefix:negative:in")
t="stage643_model_rank"
for case in ("missing_moved","bad_census","retained_cap","lost_revision"):
    q=deepcopy(r)
    if case=="missing_moved":q["ranks"][t]["moved"].pop()
    if case=="bad_census":q["ranks"][t]["moved"][0]["document_sha256"]="0"*64
    if case=="retained_cap":q["ranks"][t]["retained"][0][-1]=100
    if case=="lost_revision":q["events"].pop()
    try:
        compute(c,[q])
    except ValueError:
        print(f"PASS guarded rejection: {case}")
    else:
        raise AssertionError(f"unverified {case} was accepted")
