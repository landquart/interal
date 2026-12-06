"""Rebase exact supplemental source observations without reopening any scope."""
from pathlib import Path
import math
import sys
import json
from rank_closeout_frequency import read, rows, dump, digest
from read_conditional_documentary_ceilings import verify_documentary_ceilings

main, supplement, replay, out = map(Path, sys.argv[1:])
assert digest(main)=="03a4cd3102f253b7286c777e4dd098334b1787a5564afb39bc1b1e88696d7c18"
assert digest(supplement)=="7930c22eac85f9653331f36338261713e825cd1380f582ac36b9c782d0bb5040"
base = {(r["model"],r["key"]):r for r in rows(main)}
def identity(o):
    return o["word"],o["POS"]
for r in rows(supplement):
    key = r["model"],r["key"]
    prior = base[key]
    assert prior["after_upper_F"]==r["before_upper_F"] and prior["language"]==r["language"]=="es"
    earlier = {identity(o):o for o in prior["observations"]}
    assert set(earlier)=={identity(o) for o in r["observations"]}
    assert not any(r[k] for k in ("capture_added","lexical_frequency_added","membership_added"))
    exact_new=[]
    for o in r["observations"]:
        old = earlier[identity(o)]
        p = o["category_ceiling_evidence"]
        assert set(old["recomputed_source_bounds"])==set(o["recomputed_source_bounds"])
        for sid, value in o["recomputed_source_bounds"].items():
            prev = old["recomputed_source_bounds"][sid]
            if sid not in p:
                assert value == prev
            else:
                e = p[sid]
                # The supplemental receipts are specifically count bounds for all tagged readings.
                assert prev[1] is None and value[1]==e["ceiling_IPM"] and value[0]==0
                assert not e.get("finite_raw_lemma_aggregate_only")
                if sid=="es/lifcach_1.1_all.lemma.cleaned_ipm6.json":
                    assert e["raw_archive_sha256"]=="552d7503593f077397defa2114f1f3898a07ee76e86b2d54d7471014dc5c7ee2" and e["raw_line_count"]==844893
                elif sid=="es/es_wordlist.lemmatized_stanza_ipm6.json":
                    assert e["raw_sha256"]=="505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d"
                    assert e["raw_ipm_denominator"]==972972054 and e["enumerated_canonical_forms"]
                    assert e["source_approved_sha256"]==e["full_stanza_source_replay_receipt_approved_output_sha256"]
                else:
                    raise ValueError(f"Unexpected supplementary source {sid}")
                p[sid]=e | {"approved_sha256":e["source_approved_sha256"],
                             "finite_raw_lemma_aggregate_only":True,
                             "proof_scope":"bounded aggregate of the named exact documentary inflectional sets only"}
        exact_new.append(o | {"after_F":o["F"], "before_F":old["before_F"],
                              "category_ceiling_evidence":old["category_ceiling_evidence"] | p})
    base[key]=r | {"before_upper_F":prior["before_upper_F"], "observations":exact_new}
outer = {r["model"]:r for r in rows(replay/"documentary-outside.jsonl.gz")}
proofs = [base[k] for k in sorted(base)]
assert len(verify_documentary_ceilings(read(replay/"index.sqlite"),outer,set(outer),proofs))==len(proofs)==44
dump(out,proofs)
receipt = {"main_sha256":digest(main),"supplement_sha256":digest(supplement),"merged_sha256":digest(out),
           "rows":len(proofs),"strict_baseline":sum(r["strictly_dominated_for_documented_spelling_only"] for r in proofs),
           "no_capture_membership_or_positive_ipm":True}
out.with_name(out.name+".receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
print(receipt)
