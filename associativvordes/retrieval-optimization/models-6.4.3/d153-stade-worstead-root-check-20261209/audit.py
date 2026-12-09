"""Read-only admission check for the exact textile scope (not an index writer)."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

db, worklist, evidence = map(Path, sys.argv[1:4])
proof = json.loads(evidence.read_text(encoding="utf-8"))
payload = worklist.read_bytes()
if hashlib.sha256(payload).hexdigest() != proof["worklist_sha256"]:
    raise SystemExit("Incorrect archival worklist")
candidate = proof["candidate"]
rows = [json.loads(row) for row in payload.splitlines()]
matches = [row for row in rows if row["scope_key"] == candidate["scope_key"]]
if len(matches) != 1 or matches[0]["reference"] != "stade\tnoun" or matches[0]["counted_as_resolved"]:
    raise SystemExit("Exact held scope not found")
if candidate["canonical_model_id"] is not None or candidate["canonical_membership_id"] is not None:
    raise SystemExit("Documentary proof cannot mint canonical IDs")
if len(sys.argv[4:]) != len(proof["scans"]):
    raise SystemExit("One file per pinned scan required")
for filename, scan in zip(sys.argv[4:], proof["scans"], strict=True):
    if hashlib.sha256(Path(filename).read_bytes()).hexdigest() != scan["sha256"]:
        raise SystemExit("Scan fingerprint mismatch")
con = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
con.execute("PRAGMA query_only=ON")
family = candidate["scope_key"][0]
data = list(con.execute("SELECT id,payload FROM model WHERE family=? AND language='en' ORDER BY id", (family,)))
members = list(con.execute("SELECT id,payload FROM membership WHERE family=? AND language='en' ORDER BY id", (family,)))
if not data or not members:
    raise SystemExit("Registry has no exact family projection")
heads = {"stede", "stead", "stade", "worsted", "worstead"}
def relevant(obj):
    return str(obj.get("word") or obj.get("lexeme") or "").casefold().split("\t", 1)[0] in heads
out = {
    "scope_key": candidate["scope_key"],
    "archived_member_count": len(members),
    "archived_registry_models": [ident for ident, _ in data],
    "archived_registry_projection_sha256": hashlib.sha256(json.dumps([data,members],ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),
    "exact_head_hits_in_memberships": [ident for ident,p in members if relevant(json.loads(p))],
    "exact_head_hits_in_models": [ident for ident,p in data if any(relevant(c) for c in json.loads(p)["candidates"])],
    "archived_model_name_matches": [ident for ident, _ in data if any(h in ident for h in ("stadi","stede","worstead","worsted"))],
    "canonical_changes": False,
    "counted_as_resolved": False,
    "registry_authority_required": True,
    "scope": "archived registry only; no claim about unpublished or newer registries"
}
print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
