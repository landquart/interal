"""Sensitivity check for the last observed external French sanitas leads."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from review_frequency_model_frontier import recalc
from inventory_model_frequency_scopes import dump

FR_CODE="fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
def rows(work,name,digest):
    b=gzip.decompress((work/name).read_bytes())
    if sha256(b).hexdigest()!=digest:raise ValueError("changed exact archive witnesses")
    return list(map(json.loads,b.splitlines()))
def go(work,repo):
    fr=json.loads((work/"sanitas-original-corpus-title-occurrences-receipt.json").read_text())
    bound=rows(work,"sanitas-original-corpus-title-occurrences.jsonl.gz",fr["output_sha256"])
    d=json.loads((work/"sanitas-fr-outer-horizon-receipt.json").read_text())
    initial=rows(work,"sanitas-fr-outer-horizon-profiles.jsonl.gz",d["all_candidate_profiles_sha256"])
    q={r["word"]:r for r in initial}
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    p=json.loads((work/"wacky-public-source-receipt.json").read_text())["sources"]["fr"]
    if p["original_rows"]!=5182078 or p["approved_source"]!=FR_CODE or p["spelling_aggregates_reconciled"]!=119651:
        raise ValueError("different WaCky source scope")
    obs=[]
    for a in bound:
        w=a["word"]
        if w not in {"sanité","sanitariser"}:continue
        src=[*a["raw_wac_lemma_spelling_rows"],*a["possible_plural_wac_rows"]]
        n=sum(x[2] for x in src)
        # The count comes from the released original search, not from the
        # mere absence of a cleaned lemma. Keep scope and source limits explicit.
        c=(n*1_000_000)/p["approved_denominator_reconstructed"]
        if not n:
            hypothetical_upper=None
        else:
            # Strict only over independently enumerated raw spellings of the
            # observed noun. A newly documented orthographic equivalence can
            # enlarge the preimage and must reopen the comparison.
            hypothetical_upper=c
        s=q[w]["source_literal_bounds"];F,_=recalc(s,cfg)
        h=[dict(source=x["source"],ipm=[0,hypothetical_upper] if x["source"]==FR_CODE else x["ipm"]) for x in s]
        T,_=recalc(h,cfg)
        obs.append(dict(word=w,original_positive_wac_spelling_loci=src,
                        source_original_relative_coverage_not_assumed_complete=True,
                        currently_approved_F=F,initial_archive_incumbent_lower=d["verified_sante_F_lower"],
                        original_spelling_conditioned_hypothetical_F=T,
                        noncompetitive_only_if_native_lemma_scope_verified=T[1]<d["verified_sante_F_lower"],
                        actual_zero_imputed=False,firm_candidate_exclusion=False))
    r=dict(candidates=len(obs),conditionally_strict=sum(x["noncompetitive_only_if_native_lemma_scope_verified"] for x in obs),
       new_certified_representatives=0,production_changed=False,output_sha256=dump(work/"fr-sanitas-raw-upper-sensitivity.jsonl.gz",obs))
    (work/"fr-sanitas-raw-upper-sensitivity-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    for f in ("work","repo"):a.add_argument("--"+f,type=Path,required=True)
    x=a.parse_args();go(x.work,x.repo)
