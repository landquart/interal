"""Opt-in spelling candidates from the two native sources; never exact authority."""
from collections import defaultdict
import gzip
from hashlib import sha256
import json

from explicit_prose_routes import NATIVE_PINS

METHODS = {"native_derivation","native_derivation_2hop","native_compound","historical_direct"}


def load_explicit_prose(root):
    receipt=json.loads((root/"receipt.json").read_text(encoding="utf-8"))
    if (receipt["status"]!="diagnostic_only" or receipt["canonical_memberships_added"]!=0
        or receipt["production_changed"] is not False or receipt["independent_test_used"] is not False
        or set(receipt["source_outputs"])!=set(NATIVE_PINS)):
        raise ValueError("Invalid explicit-prose receipt")
    def check(r, lang):
        source,lines=NATIVE_PINS[lang]
        if (r["language"]!=lang or r["source_sha256"]!=source or not 1<=r["line"]<=lines
            or r["status"]!="candidate_only" or r["method"] not in METHODS
            or not r["query"].startswith("et11:element:") or not r["word"]):
            raise ValueError("Invalid explicit-prose witness")
    result=defaultdict(list)
    for lang in sorted(NATIVE_PINS):
        base=root/(lang+"-routes.jsonl")
        with gzip.open(str(base)+".gz","rb") if not base.exists() else base.open("rb") as f:
            data=f.read()
        if sha256(data).hexdigest()!=receipt["source_outputs"][lang]:
            raise ValueError("Explicit-prose output checksum mismatch")
        for line in data.splitlines():
            r=json.loads(line);check(r,lang)
            if r["method"]=="native_derivation_2hop":
                via=r["via"];check(via,lang)
                if (via["method"]!="native_derivation" or via["pos"]!=r["cited_base_pos"]
                    or via["query"]!=r["query"] or r["anchor"]!=[lang,via["word"]]):
                    raise ValueError("Invalid intermediate explicit-prose witness")
            if r["method"]=="historical_direct":
                continue
            result[r["query"],lang,r["word"]].append(r)
    return dict(result)


def attach_explicit_prose(result, overlay, query, language, word):
    if overlay is None:
        return result
    return {**result,"explicit_prose_spelling_candidates":overlay.get((query,language,word),[])}
