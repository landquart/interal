"""Recover actual original WaCky lemma spelling rows for incomplete challenger lanes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
from decimal import Decimal
import json
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load
from recover_public_wac_unigrams import SOURCES,SOURCE,read_totals,norm_ipm

def run(w,repo,raw):
    saved=json.loads((w/"wacky-public-source-receipt.json").read_text())["sources"]
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    focus=load(w,"expanded-outside-model-neighbor-spelling-bounds","output_sha256")
    out=[];by={}
    for l in ("fr","it"):
        k,pin,dataset,den,kept,lines,total=SOURCES[l]
        st=saved[l];cid=st["approved_source"]
        if digest(raw/(k+".7z"))!=pin or digest(repo/"frequency lists"/cid)!=cfg[cid]["sha256"]:
            raise ValueError("approved/original source bytes changed")
        candidates=defaultdict(list)
        for row in focus:
            if row["language"]!=l or not row["model_floor"] or row["cannot_win_this_model_by_bound"]:continue
            q,=[s for s in row["approved_source_spelling_lanes"] if s["source"]==cid]
            if q["upper_spelling_ipm"] is None:
                candidates[row["word"].lower()].append([row["model"],row["word"],row["pos"]])
        pub={q:v for rr in json.loads((repo/"frequency lists"/cid).read_text(),parse_float=Decimal).values() for q,v in rr.items()}
        want=set(candidates)
        n,c,d,sums,loci=read_totals(raw/(k+".7z"),set(pub)|want,want)
        if (n,c,d)!=(lines,total,dataset):raise ValueError("original spelling body not reproduced")
        count=sum(norm_ipm(sums[x],den)==v for x,v in pub.items())
        if count!=kept:raise ValueError("synchronized lower-case original aggregate counts changed")
        by[l]=dict(original_rows=n,approved_exact_aggregate_controls=count,words_checked=len(want),numbers=Counter())
        for h in sorted(want):
            observed=loci[h]
            a="positive_original_raw_lemma_record" if observed else "no_original_exact_spelling_not_a_numeric_zero"
            by[l]["numbers"][a]+=1
            out.append(dict(language=l,exact_lowercase_lemma=h,scoped_model_POS_routes=candidates[h],
                bound_corpus_source=cid,original_case_preserved_rows=observed,original_lemma_bucket_ipm=None if not observed else str(norm_ipm(sums[h],den)),
                dictionary_aliases_and_original_annotator_scope_need_review=True,no_positive_lexeme_frequency_inferred=True,
                publisher=SOURCE,production_changed=False))
    r=dict(original_archives_complete=2,covered_language_cases=by,production_changed=False,
        exact_bucket_frequency_never_a_whole_lexical_assignment=True,output_sha256=dump(w/"wacky-outside-exact-original-spelling-census.jsonl.gz",out))
    (w/"wacky-outside-exact-original-spelling-census-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","repo","raw"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.raw)
