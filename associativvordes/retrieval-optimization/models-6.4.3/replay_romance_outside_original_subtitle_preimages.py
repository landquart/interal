"""Reconstruct all existing FR/IT outside lemma cohorts in approved original subtitle sources."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load
import reconstruct_hermit_lookup_pipeline as hermit

def run(w,pkg,wheel,src,repo):
    spec=[("fr","2018"),("it","2016"),("it","2018")]
    wds=defaultdict(set)
    for a in load(w,"expanded-outside-model-neighbor-spelling-bounds","output_sha256"):
        if a["language"] in {"fr","it"}:
            wds[a["language"]].update({a["word"],a["word"].casefold()})
    for k,v in wds.items():hermit.TRACK[k]|=v
    locked=json.loads((w/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as e:
        for p in [e.submit(hermit.go,l,y,pkg,wheel,src,repo,locked[y+"-"+l]) for l,y in spec]:
            r=p.result()
            if not r["byte_identical_uncleaned"]:raise ValueError("historical approved intermediate does not reproduce")
            rows.append(r)
            print(r["language"],r["edition"],len(r["heads"]),flush=True)
    def st(h):
        if h["historical_intermediate"] and not h["approved_cleaned"]:return "historical_positive_original_absent_in_filtered_projection"
        if h["historical_intermediate"] and h["approved_cleaned"]:return "historical_lemma_original_with_current_filtered_row"
        if not h["historical_intermediate"] and not h["approved_cleaned"]:return "no_observed_original_normalized_spelling_preimage"
        return "unreconciled_filtered_only_spelling"
    from collections import Counter
    counts={r["language"]+"-"+r["edition"]:dict(Counter(st(q) for w,q in r["heads"].items() if w in wds[r["language"]])) for r in rows}
    p=dict(specimens=counts,full_reconstructed_approved_sources=len(rows),no_exact_lexeme_or_sense_frequency_inferred=True,
        no_frequency_cap_inferred_from_a_missing_spelling=True,source_archive_sha256=digest(pkg),production_changed=False,
        output_sha256=dump(w/"romance-outside-original-subtitle-preimages.jsonl.gz",rows))
    (w/"romance-outside-original-subtitle-preimages-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","pkg","wheel","src","repo"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.pkg,a.wheel,a.src,a.repo)
