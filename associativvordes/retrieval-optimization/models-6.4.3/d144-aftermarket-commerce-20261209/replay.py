"""Preserve a new usage witness without treating it as corpus frequency or admission."""
import hashlib
import json
import sys
from pathlib import Path

PIN = "275e13ef5b2934c0bbb74e3dcfe96f11a94791f9457d68055effc4d7ac8937e4"
KEY = ("et11:family:merc", "4f56723bf3d630052029631e0a3798ee0864cc5caf71d00d884b20a876298ca5",
       (133145, 0, "1a3949dd6f1062535d0b2029c69f5fc26b8dc9c8dda2f3d23de92b51fa96f345", "en-aftermarket-en-verb-wLnnNZWQ"))

def apply(raw):
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("not exact D143 queue")
    rows = [json.loads(l) for l in raw.splitlines()]
    targets = [x for x in rows if tuple(x['scope_key'][:2]) + (tuple(x['scope_key'][2][1:]),) == KEY]
    if len(targets) != 1 or len(rows) != 46:
        raise ValueError("exact target disagreement")
    row = targets[0]
    if row["counted_as_resolved"] or row["next_gate"] != "seek_only_new_exact_independent_attestation":
        raise ValueError("unexpected prior status")
    row["evidence"].append("d144_aps_replacement_parts_participial_use_not_unambiguous_sale_event")
    row["next_gate"] = "require_unambiguous_verbal_sale_event_or_positive_agentive_usage_not_generic_modifier"
    return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows).encode()

if __name__ == "__main__":
    result = apply(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
