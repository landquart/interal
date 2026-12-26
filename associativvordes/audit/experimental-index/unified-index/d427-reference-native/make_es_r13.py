"""Publish manually reviewed addresses and Wilson bounds of the pinned FineWeb2 frames."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

TOTAL = 265920911
POS_SHA = "5c27655927b360422dd59b1b935828f0a4ab679e7282aaa910155371ff9c09b3"


def wilson(k, n):
    z = 1.96
    d = 1 + z*z/n
    p = k/n
    mid = (p+z*z/(2*n))/d
    width = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0,mid-width), min(1,mid+width)


def build(pos_file):
    pos = Path(pos_file).read_bytes()
    if hashlib.sha256(pos).hexdigest() != POS_SHA:
        raise ValueError("Wrong official POS inventory")
    counts = {}
    for lemma, tag, count, ipm in csv.reader(io.StringIO(pos.decode()),delimiter="\t"):
        if tag == "VERB" and lemma in {"abolir","punir","definir","invitar","invertir","investir"}:
            counts[lemma] = (int(count),float(ipm))
    panel = json.loads(Path("es-r13-combined-private.json").read_bytes())
    selection = json.loads(Path("es-r13-decisions.json").read_bytes())
    rows = {}
    for word, indices in selection.items():
        frame = panel["rows"][word]
        m = frame["M"]
        n = len(frame["sample"])
        k = len(indices)
        a,b = (k/n,k/n) if m == n else wilson(k,n)
        rows[word] = {"candidate_documents":m,"sample_addresses":[row[1] for row in frame["sample"]],
                      "positive_indices":indices,"panel_lower_ipm":a*m*1_000_000/TOTAL,
                      "panel_upper_ipm":b*m*1_000_000/TOTAL,"released_lemma_pos":counts[word]}
    receipt = {"corpus":"FineWeb2-es","corpus_tokens":TOTAL,"source_sha256":panel["sources"],
               "released_lemma_pos_sha256":POS_SHA,"rows":rows,"contrast_invertir_verb":counts["invertir"]}
    Path("es-r13-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    build(sys.argv[1])
