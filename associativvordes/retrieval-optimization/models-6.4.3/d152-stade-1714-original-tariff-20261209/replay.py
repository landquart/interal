"""Apply the D152 documentary note to its exact held scope; no canonical changes."""
from pathlib import Path
import hashlib
import json
import sys

payload = Path(sys.argv[1]).read_bytes()
note = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
if hashlib.sha256(payload).hexdigest() != note["base_worklist_sha256"]:
    raise SystemExit("Unexpected worklist snapshot")
for source, verify_file in zip(note["proofs"], sys.argv[3:], strict=True):
    if hashlib.sha256(Path(verify_file).read_bytes()).hexdigest() != source["sha256"]:
        raise SystemExit("Source scan does not match verified bytes")
english, french = [p["tariff"] for p in note["proofs"]]
normalized = ("unit_count", "livres", "sols")
if any(english[k] != french[k] for k in normalized) or (english["units"], french["units"]) != ("ells", "aunes"):
    raise SystemExit("Tariff cross-check failed")
rows = [json.loads(line) for line in payload.splitlines()]
matches = [row for row in rows if row["scope_key"] == note["exact_scope_key"]]
if len(matches) != 1:
    raise SystemExit("Expected one exact scope")
row = matches[0]
if (row["language"], row["reference"], row["next_gate"], row["counted_as_resolved"]) != (
    note["language"], note["reference"], note["archive_gate"], False
):
    raise SystemExit("Archive gate mismatch")
if note["canonical_changes"] is not False or note["counted_as_resolved"] is not False or note["rank_changes"] != 0:
    raise SystemExit("Documentary overlay must remain noncanonical")
row["next_gate"] = note["next_gate"]
row["evidence"] = [*row["evidence"], "D152"]
for entry in rows:
    print(json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
