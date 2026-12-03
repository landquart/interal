"""Recover conservative source caps for literal Lexique 3.83 rows omitted by cleaning."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal
from pathlib import Path
import csv,json
from hashlib import sha256
import gzip
from inventory_model_frequency_scopes import digest,dump
from reconcile_french_prefix_pool import LEXBOOK,LEX_LOCK
from replay_raw_ipm_sources import broad,norm
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

DOC="https://openlexicon.fr/datasets-info/Lexique383/Manuel_Lexique.3.pdf#page=14"
D=Decimal
def collect(original,wants):
    if digest(original)!=LEX_LOCK:raise ValueError("original French book edition changed")
    census=defaultdict(list); minimum=1_000_000; n=0
    with original.open(encoding="utf8",newline="") as g:
        for n,r in enumerate(csv.DictReader(g,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            f=D(r["freqlemlivres"])
            if f:minimum=min(f,minimum)
            k=broad(r["lemme"])
            if k in wants:
                census[k].append((n,r["lemme"],r["cgram"],r["freqlemlivres"],r["freqlivres"],r["ortho"],r["islem"]))
    if n!=142695 or minimum!=D(".07"):raise ValueError("original source census and smallest nonzero displayed IPM drift")
    return census,n-1,minimum

def literal_cap(word,r):
    if not r or not any(norm(x[1])==norm(word) for x in r):return None,"no_literal_original_lemma_remains_unbounded"
    if any(D(a[3]) or D(a[4]) for a in r):return None,"positive_original_wordform_or_lemma_must_not_be_treated_as_zero"
    # Preserve a permissive display unit per fully visible spelling/POS.
    units=len({(norm(a[1]),a[2]) for a in r})
    return float(D(".01")*units),"exact_original_book_cap"

def run(w,repo,original):
    if digest(original)!=LEX_LOCK:raise ValueError("original French book edition changed")
    config={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    locked=config[LEXBOOK]
    if digest(repo/"frequency lists"/LEXBOOK)!=locked["sha256"] or locked["coverage"]!="unknown":
        raise ValueError("locked source changed")
    candidates=load(w,"expanded-outside-model-neighbor-spelling-bounds","output_sha256")
    wants={broad(z["word"]) for z in candidates if z["language"]=="fr"}
    census,n,minimum=collect(original,wants)
    stats=Counter();out=[]
    for z in candidates:
        if z["language"]!="fr":continue
        prior=next(g for g in z["approved_source_spelling_lanes"] if g["source"]==LEXBOOK)
        if prior["upper_spelling_ipm"] is not None:
            stats["existing_finite_frozen_book_cap"]=stats["existing_finite_frozen_book_cap"]+1;continue
        word=z["word"];r=census[broad(word)]
        hi,why=literal_cap(word,r)
        if hi is None:
            stats[why]+=1;continue
        obs=[dict(source=a["source"],ipm=[0,hi if a["source"]==LEXBOOK else a["upper_spelling_ipm"]])
             for a in z["approved_source_spelling_lanes"]]
        f,_=recalc(obs,config)
        floor=z["model_floor"]
        defeated=bool(floor and f[1]<floor and not z["cannot_win_this_model_by_bound"])
        if defeated:stats["additional_observed_challenger_strictly_noncompetitive"]+=1
        stats["exact_original_book_cap"]=stats["exact_original_book_cap"]+1
        out.append(dict(word=word,language="fr",POS=z["pos"],model=z["model"],approved_source=LEXBOOK,
            literal_original_loci=r,upper_book_IPM=hi,upper_F_after_book_witness=f[1],
            original_spelling_only_upper_F=z["bounded_F"][1],current_approved_model_floor=floor,strictly_clear_observed_scope=defeated,
            not_IPM_for_individual_sense=True,no_fabricated_zero_for_omission=True,no_membership_granted=True,
            original_source_documentation=DOC,production_changed=False))
    p=dict(original_lines=n,minimum_nonzero_printed_book_lemma_IPM=str(minimum),counts=dict(stats),
        source_census_sha256=LEX_LOCK,unchanged_approved_frequencies=True,production_changed=False,
        linked_candidate_spelling_scope_sha256=sha256(gzip.decompress((w/"expanded-outside-model-neighbor-spelling-bounds.jsonl.gz").read_bytes())).hexdigest(),
        output_sha256=dump(w/"french-original-book-observed-spelling-caps.jsonl.gz",out))
    (w/"french-original-book-observed-spelling-caps-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo","original"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.repo,q.original)
