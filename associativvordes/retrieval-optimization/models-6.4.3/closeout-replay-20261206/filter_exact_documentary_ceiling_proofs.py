"""Preserve only source ceilings covering every observed spelling and part of speech."""
from pathlib import Path
import collections
import json
import sys
from rank_closeout_frequency import read, rows, dump, digest
from read_conditional_documentary_ceilings import verify_documentary_ceilings

source, original_receipt, replay, out = map(Path, sys.argv[1:])
pins = json.loads(original_receipt.read_text())
path = replay / "documentary-outside.jsonl.gz"
assert digest(source) == pins["output_sha256"] and digest(path) == pins["source_overlay_sha256"]
outer = {r["model"]: r for r in rows(path)}
lookup = {(r["model"], x["key"]): sorted({(z["word"], z["pos"]) for z in x["observations"]}) for r in outer.values() for x in r["observed_outside_candidates"]}
exact = []
held = []
for r in rows(source):
    q = r["model"], r["key"]
    observed = sorted({(z["word"],z["POS"]) for z in r["observations"]})
    if observed == lookup[q]:
        exact.append(r)
    else:
        held.append({"model": q[0], "key": q[1], "required": lookup[q], "received": observed,
                     "comparison_applied": False})
assert len(exact)+len(held) == pins["counts"]["inspected_open_headwords_with_typed_incumbent"]
verified = verify_documentary_ceilings(read(replay/"index.sqlite"),outer,set(outer),exact)
assert len(exact) == len(verified)
dump(out,exact)
receipt = {"source_receipt": pins, "source_receipt_sha256": digest(original_receipt),
           "portable_packet_sha256": digest(out), "verified_observation_scopes":len(exact),
           "held_for_PART_OF_SPEECH_coverage":held,
           "baseline_computed_as_strict_among_exact_scopes":sum(r["strictly_dominated_for_documented_spelling_only"] for r in exact)}
out.with_name("documentary-exact-spelling-ceilings-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2,ensure_ascii=False)+"\n")
print(receipt["portable_packet_sha256"],len(exact),len(held),receipt["baseline_computed_as_strict_among_exact_scopes"])
