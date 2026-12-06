"""Explain every previously reported finite-capture claim checked against new sources."""
from pathlib import Path
import collections
import gzip
import json
import sys
from rank_closeout_frequency import rows,digest

previous,current,out=map(Path,sys.argv[1:])
def verified(replay):
    rank=json.loads((replay/"rank/receipt.json").read_text())
    path=replay/"rank/model-audit.jsonl.gz"
    assert digest(path)==rank["output_sha256"]["model-audit.jsonl.gz"]
    return rank,{r["model"]:r for r in rows(path)}
past,a=verified(previous); now,b=verified(current)
assert set(a)<=set(b)
ext={r["model"]:r for r in rows(current/"extended-outside.jsonl.gz")}
assert digest(current/"extended-outside.jsonl.gz")==now["inputs"]["extended_outside"]
stats=collections.Counter(); bylang=collections.Counter(); withdrawn=[]
for model,r in a.items():
    k=b[model]
    if not r["captured_finite_winner"]:
        continue
    if k["captured_finite_winner"]:
        stats["legacy_winners_retained_in_prior_unchallenged_inventory"]+=1
        assert model not in ext and k["captured_finite_winner"]==r["captured_finite_winner"]
        continue
    if not k["captured_finite_winner"]:
        stats["legacy_winners_withdrawn_as_completion_claims"]+=1
        bylang[k["language"]]+=1
        assert model in ext
        opened=[{"documentary_route":d,"ceiling":hi} for d,hi in k["outside_open"] if "\t" in d]
        stats["withdrawn_with_open_named_competitor"]+=bool(opened)
        stats["withdrawn_only_because_old_source_set_is_not_complete"]+=not opened
        withdrawn.append({"model":model,"language":k["language"],"prior_finite_winner":r["captured_finite_winner"],
            "current_finite_admitted_winner":k["admitted_finite_winner"],"typed_incumbent_F_lower":k["finite_F"][0],
            "added_open_spelling_POS_routes":opened})
new_only=[{"model":m,"lexeme":r["captured_finite_winner"]} for m,r in b.items() if r["captured_finite_winner"] and not a.get(m,{}).get("captured_finite_winner")]
assert all(q["model"] not in ext for q in new_only)
stats["new_finite_captures_in_unchallenged_prior_inventory"]=len(new_only)
assert stats["legacy_winners_retained_in_prior_unchallenged_inventory"]+len(new_only)==now["counts"]["captured_finite_winners"]
assert sum(bylang.values())==len(withdrawn)==past["counts"]["captured_finite_winners"]+len(new_only)-now["counts"]["captured_finite_winners"]
result={"schema":"stage643-expanded-source-reconsideration/1",
 "prior_rank_indexes":past["inputs"],"current_rank_indexes":now["inputs"],"stats":dict(stats),
 "withdrawn_by_language":dict(bylang),"withdrawn":withdrawn,"new_finite_captures_without_expanding_their_source_set":new_only,
 "membership_or_admission_changed_by_expansion":False,"global_certification_added":0,
 "claim":"A new research observation is neither admitted nor a prior membership reversal. Withdrawal removes an old coverage claim."}
out.write_bytes(gzip.compress((json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode(),mtime=0))
print(json.dumps(result["stats"],sort_keys=True))
