"""Keep typed component evidence in its actual family scope."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

# Expected exact linked component, not a claim about the whole word's ancestry.
REASONS={
"-ism":"word-formation suffix, not the ag component",
"by":"English by in cited prose is not evidence of an ag carrier",
"-ique":"adjectival suffix, not the ag component",
"cum":"Latin com-/con- constituent, not leg or manu",
"ἐπί":"Greek prefix epi-, not a nasc constituent",
"anti-":"Greek/modern anti- component, not the studied gen-/nasc boundary",
"-ly":"English adverbial suffix, not ten-/tend-",
"near":"the explicit near component is not ten-/tend-",
"aux":"French grammatical/etymology link is not the queried ven- constituent",
"de":"the Latin preposition is not a manu component",
}

def run(work):
    b=gzip.decompress((work/"full-carrier-reopening-4488.jsonl.gz").read_bytes())
    p=json.loads((work/"full-carrier-reopening-receipt.json").read_text())
    if sha256(b).hexdigest()!=p["output_uncompressed_sha256"]:raise ValueError("coverage drift")
    out=[]
    for r in map(json.loads,b.splitlines()):
        lane=r["forward_lane"]
        if lane not in ("exact_typed_head_edge_needs_family_scope","existing_registered_origin_route_needs_exact_scope"):continue
        if lane=="exact_typed_head_edge_needs_family_scope":
            reasons=[REASONS[t["source_title"]] for t in r["typed_source_links"]]
            status="cited_component_does_not_establish_this_family"
        else:
            reasons=["The retained origin route belongs to "+x["root_id"]+", not to "+r["query"]+". No word-wide transfer."
                for x in r["prior_registered_routes"]]
            status="independent_existing_root_route_do_not_transfer"
        if not reasons:raise ValueError("lack of explicit mismatch decision")
        out.append({**r,"carrier_audit_status":status,"reasons":sorted(set(reasons)),
                    "membership_status":"insufficient_evidence_for_this_path"})
    if len(out)!=29:raise ValueError("finite route audit incomplete")
    report={"pairs":len(out),"statuses":dict(Counter(r["carrier_audit_status"] for r in out)),
      "sha256":dump(work/"exact-carrier-family-edges-29.jsonl.gz",out),"production_changed":False}
    (work/"exact-carrier-family-edges-receipt.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
