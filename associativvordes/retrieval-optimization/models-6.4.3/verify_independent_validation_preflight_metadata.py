"""Verify review readiness from public-facing packet metadata without opening labels."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile
import json
from inventory_model_frequency_scopes import digest

def run(w,current,previous,repo):
    # Never read the candidate tables, answer template, projection, or any
    # labels here. These manifests only describe whether review occurred.
    def manifest(p):
        with ZipFile(p) as z:
            return json.loads(z.read("manifest.json"))
    a=manifest(current);b=manifest(previous)
    old=json.loads((repo/"audit/associative-index-stage-5.5/final-receipt.json").read_text())
    g=next((o["independentTest"] for o in old.values() if isinstance(o,dict) and "independentTest" in o),{})
    if (a["dataset_id"],a["candidate_spelling_count"],a["family_count"],a["connected_groups"])!=(
        b["dataset_id"],b["candidate_spelling_count"],b["family_count"],b["connected_groups"]):
        raise ValueError("comparison packet is not that same candidate frame")
    if a["source_packet_sha256"]!=digest(previous):raise ValueError("older candidate packet pin disagrees")
    p=dict(candidate_spellings=a["candidate_spelling_count"],earlier_validation_families=a["family_count"],
        independent_review_finished=a["independently_reviewed"],answer_template_is_blank=a["answer_template_blank"],
        reviewed_closed_scientific_test_available=bool(g.get("authorized") and a["sealed_test"] and a["independently_reviewed"]),
        internal_review_not_a_closed_independent_sample=not a["sealed_test"],
        applicable_scope=a["scope"],preflight_allowed_population_estimate=a["population_estimate_eligible"],
        approved_frozen_external_gate=g.get("authorized",False),current_internal_packet_sha256=digest(current),
        standalone_prior_packet_sha256=digest(previous),none_of_candidate_or_rating_files_opened=True,
        production_changed=False)
    (w/"stage643-independent-validation-metadata-preflight.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","current","previous","repo"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.current,q.previous,q.repo)
