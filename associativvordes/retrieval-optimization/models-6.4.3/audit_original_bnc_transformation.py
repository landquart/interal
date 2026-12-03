"""Reconcile literal BNC surface counts without guessing the approved lemmatizer."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_HALF_UP
import json
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql

PIN="5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e"
URL="https://github.com/ssharoff/robust/blob/0c167487798b804c9128f4bf35558ea8fc1772df/bnc-clean2.num"
SID="en/bnc-clean2.lemmatized_spacy_ipm6.json"
DEN=95796123
Q=Decimal("0.000001")

def run(work,source,repo,base):
    if digest(source)!=PIN or digest(base)!=BASE_LOCK:raise ValueError("orig frequency records not exact")
    p=repo/"frequency lists"/SID
    current={w:(k,Decimal(s)) for k,v in json.loads(p.read_text(),parse_float=Decimal).items() for w,s in v.items()}
    with sql(base) as d:
        want={w for w, in d.execute("SELECT word FROM spelling_frequency WHERE language='en' AND mode='exact'")}
    totals=defaultdict(list);allrows=0
    with source.open(encoding="utf8") as f:
        for n,line in enumerate(f,1):
            allrows+=1
            w,*a=line.rstrip("\r\n").split("\t")
            if len(a)!=4:continue
            raw,adjusted,*_=map(int,a)
            if w in current or w in want:totals[w].append((n,raw,adjusted))
    results=Counter();rows=[]
    for w in sorted(set(current)|want):
        r,x=current.get(w,(None,None));source_loc=totals.get(w,[])
        same=len(source_loc)==1 and x is not None and (
             Decimal(source_loc[0][1])*1_000_000/DEN).quantize(Q,rounding=ROUND_HALF_UP)==x
        stage=("one_literal_raw_row_replays_approved_spelling_amount" if same else
               "approved_value_with_nonidentical_literal_source_count" if source_loc and x is not None else
               "no_literal_raw_row_for_approved_headword" if x is not None else
               "no_approved_literal_spelling_row")
        if r is not None:results[stage]+=1
        if w in want:
            rows.append(dict(word=w,language="en",approved_source=SID,approved_rank=r,condition=stage,
               approved_spelling_IPM=str(x) if x is not None else None,source_locations=source_loc,
               exact_lexeme_ipm_transferred=False,sense_ipm_transferred=False))
    receipt=dict(source=URL,original_sha256=PIN,source_surface_rows=allrows,
        approved_source_sha256=digest(p),approved_spelling_rows=len(current),
        official_frequency_normalizer_reconstructed_from_exact_raw_buckets=DEN,
        approved_comparison_counts=dict(results),scope_count=len(rows),
        scope_sha256=dump(work/"bnc-original-surface-diagnostics.jsonl.gz",rows),
        representation="word forms, absolute and Winsorized counts, no POS or lemma identity",
        production_changed=False,new_exact_lexeme_allocations=0)
    (work/"bnc-original-surface-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","repo","base"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.repo,a.base)
