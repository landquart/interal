"""Refine only the documentary gates of the eight exact D141 ST/stabulum rows."""
import hashlib
import json
import sys
from pathlib import Path

PIN = "b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015"
RAIL = (297276, 0)
HORSE_VERB = (44482, 0)
EXISTING = {(307646, 0), (307646, 1), (625252, 0), (574818, 0),
            (578411, 0), (129947, 0)}
GATE = "register_en_st_stabulum"

def apply(data):
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("not the exact D141 remaining queue")
    rows = [json.loads(x) for x in data.splitlines()]
    targets = [x for x in rows if x["pending_registry_dependency"] == GATE]
    keys = [tuple(x["scope_key"][2][1:3]) for x in targets]
    if len(keys) != 8 or set(keys) != EXISTING | {RAIL, HORSE_VERB}:
        raise ValueError("registry dependency drift")
    for row, key in zip(targets, keys):
        if row["counted_as_resolved"] or row["language"] != "en" or row["scope_key"][0] != "et11:family:st":
            raise ValueError("unexpected record status")
        if key == RAIL:
            row["evidence"].append("d142_1893_rail_semantic_bridge")
            row["d142_source_gate"] = "documented_rail_base_and_stable_metaphor_match"
            row["next_gate"] = "require_exact_admissibility_and_registry_authority_do_not_research_rail_base_again"
        elif key == HORSE_VERB:
            row["evidence"].append("d142_2021_literal_productive_unstable_with_1612_figurative_disambiguation")
            row["d142_source_gate"] = "literal_productive_use_verified_not_independent_standard_lexicalization"
            row["next_gate"] = "assess_lexicalization_without_using_1612_figurative_witness_then_verify_registry_authority"
    assert len(rows) == 46 and not any(r["counted_as_resolved"] for r in rows)
    return "".join(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for x in rows).encode()

if __name__ == "__main__":
    result = apply(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
