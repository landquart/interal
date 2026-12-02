"""Read-only, candidate-only source replay overlay for the experimental CLI."""
from collections import defaultdict
import hashlib
import json

METHODS = frozenset(("typed_ancestry","typed_component","labelled_origin"))

def load_overlay(root):
    receipt = json.loads((root / "receipt.json").read_text(encoding="utf-8"))
    editions={x["edition"]:x for x in receipt.get("sources",[])}
    if (receipt.get("schema")!="interal/6.4.1/raw-source-replay/1"
        or receipt.get("canonical_memberships_added")!=0 or receipt.get("production_changed") is not False
        or set(editions)!={"de","ru",*("enwiktionary-"+l for l in ("de","en","es","fr","it","ru"))}):
        raise ValueError("Invalid or incomplete source replay receipt")
    path=root/"route-candidates.jsonl"
    with path.open("rb") as file:
        if hashlib.file_digest(file,"sha256").hexdigest()!=receipt["output_pins"][path.name]:
            raise ValueError("Raw replay route checksum mismatch")
    routes=defaultdict(list)
    with path.open(encoding="utf-8") as file:
        for line in file:
            item=json.loads(line)
            q,l,w=(item[x] for x in ("query","language","word"))
            witness=item["witness"]
            edition=editions.get(witness["edition"],{})
            if (item["status"]!="candidate_only" or item["method"] not in METHODS
                or (witness["language"],witness["word"])!=(l,w) or witness["anchor"]["query"]!=q
                or edition.get("sha256")!=witness["source_sha256"]
                or not 1<=witness["line"]<=edition["lines"]):
                raise ValueError("Invalid raw replay candidate witness")
            routes[q,l,w].append(item)
    return dict(routes)

def append_candidates(existing, overlay, query, language, word):
    if overlay is None:
        return existing
    return {**existing,"raw_source_spelling_candidates":overlay.get((query,language,word),[])}
