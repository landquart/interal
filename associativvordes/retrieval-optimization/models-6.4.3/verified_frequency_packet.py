"""Validate reusable documentary packets passed to exact original-frequency readers."""
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from verify_english_gcide_first_models import load

SLUG=re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
POSITIONS={"en":{"noun","verb","adj","adv"},"fr":{"noun","verb","adj","adv"},
           "it":{"noun","verb","adj","adv"},"de":{"noun","verb","adj","adv"},
           "es":{"noun","verb","adj","adv"},"ru":{"noun","verb","adj","adv"}}
CANONICAL={"fr":{"noun":"nom","verb":"verbe","adj":"adjectif","adv":"adverbe"}}
def verify(w: Path,slug: str):
    if len(slug)>90 or not SLUG.fullmatch(slug):raise ValueError("documentary packet must be a plain versioned slug")
    receipt=json.loads((w/(slug+"-receipt.json")).read_text())
    raw=gzip.decompress((w/(slug+".jsonl.gz")).read_bytes())
    if receipt.get("production_changed") is not False or sha256(raw).hexdigest()!=receipt["output_sha256"]:
        raise ValueError("documentary packet source digest mismatch")
    scopes={r["scope"]:r for r in load(w,"integrated-model-scope-evidence","scope_sha256")}
    allowed={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}
    seen=set()
    for r in map(json.loads,raw.splitlines()):
        i=r["archive_id"];l=r["language"];m=r["stable_model"];f=r["family"]
        prefix=f"stage643:model:{f.split(':')[-1]}:{l}:"
        if not i.startswith("et11:membership:") or i in seen or not m.startswith(prefix) or not r["first_component"] or not r["reference"] or r["production_changed"] is not False:
            raise ValueError("the documentary packet contains an unbound, duplicate, or incompatible scope")
        if r.get("membership_unchanged",not r.get("membership_changed",True)) is not True or r.get("frequency_transferred",not r.get("no_frequency_imputed",False)) is not False:
            raise ValueError("documentary packet claims authority over a normative or frequency operation")
        if r["exact_archive_POS"] not in POSITIONS.get(l,set()):raise ValueError("unrecognized exact archival word class")
        old=scopes[i]
        if tuple(old[k] for k in ("language","word","family","lexeme","sense"))!=tuple(r[k] for k in ("language","word","family","lexeme","sense")) or old["role"]=="base" or old["authority"] not in allowed or old["documented_model"] not in (None,m):
            raise ValueError("documentary packet does not bind the same exact accepted lexical scope")
        seen.add(i)
    if not seen:raise ValueError("documentary packet is blank")
    return slug

def canonical_pos(p,lang):
    return CANONICAL.get(lang,{}).get(p,p)
