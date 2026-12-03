"""Recover the publisher-original subtitle counts behind nine approved spelling lists."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from decimal import Decimal,ROUND_HALF_UP
import json
from pathlib import Path
from inventory_model_frequency_scopes import digest
SRC="https://github.com/hermitdave/FrequencyWords/tree/525f9b560de45753a5ea01069454e72e9aa541c6/content"
PINS={
 "2016-en":("188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800",534751689,847619),
 "2016-es":("01b2329f998c4bbffb34c89ed64ba3d8c6e11dc92d4ce1606b098c10e54399f9",356348667,747213),
 "2016-it":("bbbbc4596e7c0d9a1192bb0b7ba851f7297bc4cab5da11cc7dbb4ee65631abf7",186145416,453885),
 "2018-de":("a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc",155349177,800282),
 "2018-en":("7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506",690871569,969578),
 "2018-es":("b4794c425f3500c21a0ff9367175e36795a978c928a36670e9ad6ae206fb7728",421804322,818032),
 "2018-fr":("dda23c3025fc195b3a7996af26371dcf3abd1aa2cd7218dbbb7c92a49780ab0c",290030131,491346),
 "2018-it":("b23b0c6a3f59c1da1c7caa667b9df5699e95323fee20a05f343c7d7dae73c4be",241444114,516406),
 "2018-ru":("32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30",152944432,179811)
}
Q=Decimal(".000001")
def run(work,repo,raw):
    out={}
    for key,(pin,n,expected) in PINS.items():
        y,l=key.split("-"); f=raw/(key+".txt")
        if digest(f)!=pin:raise ValueError("publisher raw source changed")
        p=next((repo/"frequency lists"/l).glob("hermit_"+y+"*"))
        locked={w:v for b in json.loads(p.read_text(),parse_float=Decimal).values() for w,v in b.items()}
        rows=0; counts=defaultdict(int); total=0; skipped=0
        for line in f.open(encoding="utf8"):
            rows+=1
            w,_,v=line.rstrip("\r\n").rpartition(" ")
            if not v.isdigit():
                skipped+=1;continue
            total+=int(v)
            if w in locked:counts[w]+=int(v)
        a=sum((Decimal(v)*1_000_000/n).quantize(Q,rounding=ROUND_HALF_UP)==locked[w] for w,v in counts.items())
        if a!=expected:raise ValueError("unreproducible exact surface counts")
        out[key]=dict(source=f"{SRC}/{y}/{l}/{l}_full.txt",original_sha256=pin,raw_line_count=rows,raw_corpus_count=total,
          nonnumeric_rows=skipped,approved_path=l+"/"+p.name,approved_sha256=digest(p),approved_rows=len(locked),
          reported_candidate_divisor=n,exact_literal_reconciliations=a,remaining_rows=len(locked)-a,
          no_wordform_to_lexeme_identity_inferred=True)
    r=dict(original_source_files=len(out),overt_count_checks=sum(x["exact_literal_reconciliations"] for x in out.values()),
           approved_spelling_records=sum(x["approved_rows"] for x in out.values()),public_sources=out,
           summary="Exact literal raw-wordform coincidences under modal divisors only; remaining lemmatization or cleanup unresolved.",
           frequency_source_counts_replaced=False,production_changed=False)
    (work/"subtitle-raw-surface-audit-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in r.items() if k!="public_sources"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo","raw"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.raw)
