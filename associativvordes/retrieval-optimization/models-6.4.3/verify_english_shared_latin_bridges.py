"""Apply explicitly examined shared English source evidence to exact archived scopes."""
from argparse import ArgumentParser
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load
from reopen_classical_model_chains import LS_URL

DECISIONS={
 "civility":"The literal stem in the Latin source is civilitas, formed on civilis; -itas follows first -ilis.",
 "inquisition":"The Latin process noun inquisitio follows the verb inquiro, with independently attested direction in-.",
 "tenacity":"The literal source tenacitas continues tenax; the abstract ending is later than -ax.",
 "vacuous":"The printed Latin borrowing vacuus has an independently anchored -uus formation."
}
def main(w):
    cases=load(w,"english-shared-latin-candidate-bridge-review","output_sha256")
    x={v["word"]:v for v in cases};out=[]
    if set(x)!=set(DECISIONS)|{"contemporary"}:raise ValueError("review of this frozen set must account for all possibilities")
    for k,reason in sorted(DECISIONS.items()):
        z=x[k];e,=z["raw_evidence_paths"]
        if not z["no_automatic_scope_or_model_assignment"]:raise ValueError("unreviewed detector mistakenly made a decision")
        out.append(dict(archive_id=z["scope"],family=z["family"],language="en",word=k,lexeme=z["lexeme"],sense=z["sense"],
            first_component=z["candidate_first_component"],stable_model=z["new_model_candidate"],
            reference=[z["exact_GCIDE_source"],[z["source_record"],LS_URL,e]],decision_reason=reason,
            model_pool_closed=False,normative_membership_changed=False,production_changed=False))
    h=dict(exact_manually_reconciled_scopes=len(out),specific_held_routes=["contemporary"],
           hold_reason="A later but independently important prefix is explicit. The sole target base match does not resolve the first component.",
           production_changed=False,output_sha256=dump(w/"english-shared-latin-verified-bridges.jsonl.gz",out))
    (w/"english-shared-latin-verified-bridges-receipt.json").write_text(json.dumps(h,sort_keys=True,indent=2)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    a=p.parse_args();main(a.work)
