"""Nonbinding sensitivity for reviewed neutral protected scenarios, excluding owner negatives."""
from collections import defaultdict
from pathlib import Path
import gzip
import json
import sys
import tempfile

from rank_closeout_frequency import compute, read, rows, dump, digest

def run(root, owner, freq, pack, proof):
    if digest(proof) != "62e18d537ee0e7694ec94c9bbb247ab9ad7e141b33e8b2269d9bba98cec3d8a7":
        raise ValueError("unreviewed neutral scenario input")
    doc=json.loads(proof.read_text())
    assert doc["actual_model_or_membership_changes"]==doc["actual_certification_changes"]==doc["provider_calls"]==0
    before=root/"remaining.jsonl.gz"; index=root/"index.sqlite"
    observed=root/"documentary-outside.jsonl.gz"
    ceil=pack/"documentary-exact-spelling-ceilings.jsonl.gz"
    rank=json.loads((root/"rank/receipt.json").read_text())
    assert digest(owner)==doc["owner_base_sha256"]
    assert {k:digest(x) for k,x in {
        "index":index,"queue":before,"documentary_outside":observed,"documentary_ceilings":ceil,"frequency":freq}.items()}=={
        k:rank["inputs"][k] for k in ("index","queue","documentary_outside","documentary_ceilings","frequency")}
    extended=None
    if "extended_outside" in rank["inputs"]:
        extended=root/"extended-outside.jsonl.gz"
        assert digest(extended)==rank["inputs"]["extended_outside"]
    extended_ceil=None
    if "extended_ceilings" in rank["inputs"]:
        extended_ceil=root/"extended-ceilings.jsonl.gz"
        assert digest(extended_ceil)==rank["inputs"]["extended_ceilings"]
    inherited=None
    if "inherited_role_gate" in rank["inputs"]:
        inherited=pack/"exact-inherited-role-methodology-review.json.gz"
        assert digest(inherited)==rank["inputs"]["inherited_role_gate"]
    freeze=read(owner); catalogue=read(index)
    group=defaultdict(list)
    q={x["id"]:x for x in rows(before)}
    for x in doc["cases"]:
        i=x["scope"]; r=q[i]; d=freeze.execute("SELECT payload FROM archival_diagnostic WHERE id=?",(i,)).fetchone()
        if x["word"] in ("tendon","scent") or not r["protected"] or x["applied"] or not d:
            raise ValueError(f"{i} is not an allowed neutral protected comparison")
        d=json.loads(d[0])
        assert r["lexeme"]==d["lexeme_id"]==x["lexeme"] and d["sense_id"]==x["sense"]
        assert (r["word"],r["language"],r["family"],d["gloss"])==(x["word"],x["language"],x["family"],x["gloss"])
        assert not catalogue.execute("SELECT 1 FROM binding WHERE membership_id=?",(i,)).fetchone()
        flag=catalogue.execute("SELECT protected FROM residual WHERE id=?",(i,)).fetchone()
        assert bool(flag and flag[0])==x["sqlite_protected"]
        group[x["paired_scenario_group"]].append(x)
    protected=json.loads((pack/"protected-aliases-1.json").read_text())["matched_protected_aliases"]
    ordinary=list(rows(pack/"exact-owner-archive-aliases.jsonl.gz"))
    models=json.loads((pack/"reviewed-latin-model-aliases-1.json").read_text())["canonical_model_aliases"]
    base=list(rows(root/"rank/model-audit.jsonl.gz"))
    out={}
    for name,cases in sorted(group.items()):
        scope_set={c["scope"]:c for c in cases}
        dimensions={(c["family"],c["language"]) for c in cases}
        assert len(dimensions)==1 and len({len(c["hypotheses"]) for c in cases})==1
        def impact(rr):
            return {x["model"]:{k:x[k] for k in ("finite_F","A","finite_P","admitted_finite_winner",
                                                 "captured_finite_winner","global_certified","finite_top_five")}
                    for x in rr if (x["family"],x["language"]) in dimensions}
        branches={"held":impact(base)}
        with tempfile.TemporaryDirectory() as work:
            for j in range(len(cases[0]["hypotheses"])):
                alt={i:c["hypotheses"][j]["model"] for i,c in scope_set.items()}
                queue=Path(work)/"neutral.jsonl.gz"
                dump(queue,[r | {"alternative_models":[{"model":alt[i]}]} if i in alt else r for i,r in q.items()])
                treatment=[c | {"documented_model":alt[i],"archive_membership_id":""} for i,c in scope_set.items()]
                _, rr, _=compute(index,queue,freq,pack.parent/"cross-source-model-frontier-ranking.jsonl.gz",
                                 scenario=treatment,protected_aliases=protected,ordinary_aliases=ordinary,
                                 model_aliases=models,documentary_outside=observed,documentary_ceilings=ceil,extended_outside=extended,extended_ceilings=extended_ceil,inherited_gate=inherited)
                branches[f"conditional_{j+1}"]={"proposed_models":alt,"rank":impact(rr)}
        out[name]={"scopes":sorted(scope_set),"branches":branches}
    assert digest(index)==rank["inputs"]["index"] and digest(before)==rank["inputs"]["queue"]
    return {"schema":"stage643-neutral-protected-sensitivity/1","index_sha256":rank["inputs"]["index"],
            "queue_sha256":rank["inputs"]["queue"],"provenance_sha256":digest(proof),
            "counterfactual_only":True,"actual_membership_or_model_changes":0,
            "actual_global_certifications":rank["counts"]["globally_certified"],"campaigns":out}

if __name__=="__main__":
    root, owner, freq, pack, proof, output = map(Path,sys.argv[1:])
    x=run(root,owner,freq,pack,proof)
    output.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
