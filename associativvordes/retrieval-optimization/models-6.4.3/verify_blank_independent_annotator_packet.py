"""Prove only that the disclosure-free independent annotation template is empty and disabled."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

def run(w):
    a=w/"independent-annotator-instructions-draft.md"
    b=w/"independent-annotator-blank-form.json"
    book=a.read_text();q=json.loads(b.read_text())
    if q["authorization_gate"] is not False or "authorization_gate=false" not in book:
        raise ValueError("template must not authorize labeling or a scientific score")
    rest=dict(q);rest.pop("authorization_gate");rest.pop("protocol_version")
    def blank(x):
        if isinstance(x,dict):return all(blank(v) for v in x.values())
        if isinstance(x,list):return all(blank(v) for v in x)
        return x is None
    if not blank(rest) or any(x in book for x in ("et11:membership:","et11:lexeme:","stage643:model:")):
        raise ValueError("source definition, reviewer output, or actual lexical rows must not be packaged")
    for h in ("членство","цепоч","представител"):
        if h not in book.casefold():raise ValueError("missing evidence lane in reviewer guidance")
    p=dict(only_blank_reviewer_materials_prepared=True,score_or_official_evaluation_permission_granted=False,
       no_independent_dataset_selected_or_released=True,reviewer_recruitment_not_performed=True,
       archived_source_rows_or_predictions_disclosed=False,scored_items=0,
       instruction_bytes_sha256=sha256(a.read_bytes()).hexdigest(),blank_form_bytes_sha256=sha256(b.read_bytes()).hexdigest(),
       production_changed=False)
    (w/"stage643-blank-independent-annotator-packet-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p)
if __name__=="__main__":
    a=ArgumentParser();a.add_argument("--work",type=Path,required=True);run(a.parse_args().work)
