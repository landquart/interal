"""Model-impact calculations for evidence disputes; ranks only, never writes the catalogue."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

from rank_closeout_frequency import compute, digest, dump, rows, read

CASES = (
    {"scope": "et11:membership:5831", "sense": "et11:sense:5831", "lexeme": "et11:lexeme:5831",
     "family": "et11:family:labor", "language": "fr", "word": "laboratoire",
     "choices": {"Scientific Latin loan": "stage643:model:labor:fr:latin-pivot:laboratorium",
                 "Direct learned French formation": "counterfactual:fr:labor:learned-supine-oir"}},
    {"scope": "et11:membership:11254", "sense": "et11:sense:11254", "lexeme": "et11:lexeme:11254",
     "family": "et11:family:strig", "language": "es", "word": "constreñir",
     "choices": {"con- under a permitted correspondence": "stage643:model:strig:es:prefix:together:con"}},
)

def run(replay: Path, freq: Path, bundle: Path) -> dict:
    src = replay / "remaining.jsonl.gz"
    ix = replay / "index.sqlite"
    documentation = replay / "documentary-outside.jsonl.gz"
    prior = json.loads((replay / "rank/receipt.json").read_text())
    for name, path in (("index", ix), ("queue", src), ("frequency", freq), ("documentary_outside", documentation)):
        if digest(path) != prior["inputs"][name]:
            raise ValueError(f"{name} fingerprint drift")
    docceil = None
    if "documentary_ceilings" in prior["inputs"]:
        docceil = bundle / "documentary-exact-spelling-ceilings.jsonl.gz"
        if digest(docceil) != prior["inputs"]["documentary_ceilings"]:
            raise ValueError("reviewed spelling ceiling fingerprint drift")
    extended = None
    if "extended_outside" in prior["inputs"]:
        extended = replay / "extended-outside.jsonl.gz"
        if digest(extended) != prior["inputs"]["extended_outside"]:
            raise ValueError("extended source fingerprint drift")
    extended_ceil = None
    if "extended_ceilings" in prior["inputs"]:
        extended_ceil = replay / "extended-ceilings.jsonl.gz"
        if digest(extended_ceil) != prior["inputs"]["extended_ceilings"]:
            raise ValueError("extended corpus ceiling fingerprint drift")
    inherited = None
    if "inherited_role_gate" in prior["inputs"]:
        inherited = bundle / "exact-inherited-role-methodology-review.json.gz"
        if digest(inherited) != prior["inputs"]["inherited_role_gate"]:
            raise ValueError("reviewed inherited role fingerprint drift")
    sql = read(ix)
    base = {r["model"]: r for r in rows(replay / "rank/model-audit.jsonl.gz")}
    def aliases(name):
        payload = json.loads((bundle / name).read_text())
        return next(v for v in payload.values() if isinstance(v, list)) if isinstance(payload, dict) else payload
    protected = aliases("protected-aliases-1.json")
    obs = list(rows(src))
    all_scope = {r["id"]: r for r in obs}
    reports = []
    for case in CASES:
        scope = case["scope"]
        r = all_scope[scope]
        key = case["family"], case["language"]
        if (r["protected"] or tuple(r[x] for x in ("family", "language")) != key
                or (r["lexeme"], r["word"]) != (case["lexeme"], case["word"])):
            raise ValueError("case scope changed")
        if sql.execute("SELECT 1 FROM binding WHERE membership_id=?", (scope,)).fetchone():
            raise ValueError("cannot model a case already bound")
        pin_identity = sql.execute("SELECT family, language, lexeme_id, sense_id FROM membership WHERE id=?", (scope,)).fetchone()
        if pin_identity and pin_identity != (*key, case["lexeme"], case["sense"]):
            raise ValueError("case archive identity changed")
        def summarize(rr):
            return {x["model"]: {k: x[k] for k in (
                "finite_F", "A", "finite_P", "admitted_finite_winner", "captured_finite_winner",
                "finite_top_five", "global_certified")} for x in rr if (x["family"], x["language"]) == key}
        choices = {"held baseline": summarize(base.values())}
        with tempfile.TemporaryDirectory() as work:
            for label, model in case["choices"].items():
                q = Path(work) / "pending.jsonl.gz"
                dump(q, [x if x["id"] != scope else x | {"alternative_models": [{"model": model}]} for x in obs])
                _, rr, _ = compute(ix, q, freq, bundle.parent / "cross-source-model-frontier-ranking.jsonl.gz",
                                   scenario=case | {"documented_model": model, "archive_membership_id": ""},
                                   protected_aliases=protected,
                                   ordinary_aliases=list(rows(bundle / "exact-owner-archive-aliases.jsonl.gz")),
                                   model_aliases=aliases("reviewed-latin-model-aliases-1.json"),
                                   documentary_outside=documentation,documentary_ceilings=docceil,extended_outside=extended,extended_ceilings=extended_ceil,inherited_gate=inherited)
                choices[label] = summarize(rr)
        if any(m["global_certified"] for choice in choices.values() for m in choice.values()):
            raise ValueError("counterfactual cannot certify global selection")
        reports.append({"case": case, "conditional_outcomes": choices})
    return {"schema": "stage643-exact-counterfactual/1",
            "source_hashes": prior["inputs"], "cases": reports, "globally_certified": 0,
            "model_assignment_or_membership_changed": False,
            "actual_results_unchanged": True, "counterfactuals_do_not_shrink_actual_bounds": True}

if __name__ == "__main__":
    replay, freq, bundle, output = map(Path, sys.argv[1:])
    result = run(replay, freq, bundle)
    output.write_text(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2) + "\n")
