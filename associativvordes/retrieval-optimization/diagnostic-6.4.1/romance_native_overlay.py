"""Experimental native-edition spelling candidates; never scoped authority."""
import gzip
from collections import defaultdict
from hashlib import sha256
import json
import re

from romance_native_routes import SOURCE, RULES, FRAG
from explicit_prose_routes import POS_MAP

# Only measured, productive language/method pairs are exposed.
ADOPTED = {"es": frozenset({"affix", "historical"})}
FIELD = "romance_native_spelling_candidates"


def load_romance(root):
    r=json.loads((root/"receipt.json").read_text(encoding="utf-8"))
    if (r.get("status")!="diagnostic_only" or r.get("sources")!=SOURCE
        or r.get("canonical_memberships_added")!=0 or r.get("independent_test_used") is not False
        or r.get("production_changed") is not False or set(r["uncompressed_sha256"])!=set(SOURCE)):
        raise ValueError("Invalid Romance experiment receipt")
    out=defaultdict(list)
    for lang in sorted(ADOPTED):
        body=gzip.decompress((root/(lang+"-routes.jsonl.gz")).read_bytes())
        if sha256(body).hexdigest()!=r["uncompressed_sha256"][lang]:
            raise ValueError("Romance route output checksum mismatch")
        seen=set()
        for row in map(json.loads,body.splitlines()):
            query,word,pos,method=(row[k] for k in ("query","word","pos","method"))
            key=(query,lang,word,pos,method)
            if (key in seen or row.get("status")!="candidate_only" or row.get("language")!=lang
                or row.get("pin")!=SOURCE[lang] or not 1<=row["line"]<=r["editions"][lang]["source_lines"]
                or not query.startswith("et11:element:") or not word or pos not in set(POS_MAP.values())
                or method not in {x[0] for x in RULES[lang]} or row["key"][0] not in FRAG
                or not re.fullmatch(r"[a-f0-9]{64}",row["raw_sha256"])):
                raise ValueError("Invalid Romance route")
            seen.add(key)
            if method in ADOPTED[lang]:
                out[key[:3]].append(row)
    return dict(out)


def attach_romance(result, overlay, query, language, word):
    if overlay is None:
        return result
    excluded=any(r.get("status")=="excluded" for r in result.get("owner_scope_decisions",()))
    excluded|=any(r.get("status")=="later_exclusion" for r in result.get("reconciled_archival_scopes",()))
    return {**result,FIELD: [] if excluded else overlay.get((query, language, word), [])}
