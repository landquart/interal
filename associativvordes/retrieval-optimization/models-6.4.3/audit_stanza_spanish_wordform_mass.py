"""Reconcile the approved Spanish mixed-source numbers at the wordform / lexeme boundary."""
from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal,ROUND_HALF_UP
import json,tarfile
from pathlib import Path
from inventory_model_frequency_scopes import digest
from review_frequency_model_frontier import recalc

RAW="505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d"
MIN="86c63d100271a803d58981b7c5a616599a2af04515736510c36f97075ba53834"
SOURCE="es/es_wordlist.lemmatized_stanza_ipm6.json"
DEN=972972054
Q=Decimal(".000001")
R=Decimal(1_000_000)
WORDFORMS={"valor":("valor","valores"),"audición":("audición","audiciones")}
def ipm(n):
    return (Decimal(n)*R/DEN).quantize(Q,rounding=ROUND_HALF_UP)
def read(p):
    return {w:(int(r),x) for r,g in json.loads(p.read_text(),parse_float=Decimal).items() for w,x in g.items()}
def run(work,repo,raw,filtered):
    if (digest(raw),digest(filtered))!=(RAW,MIN):raise ValueError("different original approved upstream observations")
    with tarfile.open(raw,"r:gz") as x:
        f=x.extractfile("es_wordlist.json")
        if f is None:raise ValueError("missing source member")
        source=json.load(f)
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    locked=repo/"frequency lists"/SOURCE
    if digest(locked)!=cfg[SOURCE]["sha256"]:raise ValueError("different approved list")
    lex=read(locked);words=read(filtered)
    def count(x):
        return int((Decimal(x)*DEN/R).to_integral_value(rounding=ROUND_HALF_UP))
    back={w:count(v[-1]) for w,v in words.items()}
    lexc={w:count(v[-1]) for w,v in lex.items()}
    if sum(back.values())!=DEN or sum(lexc.values())!=DEN:raise ValueError("different preserved denominator")
    if not all(ipm(n)==Decimal(words[w][1]) for w,n in back.items()):
        raise ValueError("printed wordform IPM no longer round-trips")
    delta=Counter(str(ipm(n)-Decimal(lex[w][1])) for w,n in lexc.items())
    under=Counter()
    for w,c in source.items():
        if w.lower() in {"valor","valores","audición","audiciones","audicionar"}:under[w.lower()]+=c
    out={}
    for w,forms in WORDFORMS.items():
        assert forms[0]==w
        exact_sum=sum(back[x] for x in forms)
        # The isolated lower-case singular is an ordinary noun. The other
        # spelling can be an inflection of a separate verb. Do not assign it.
        omit=under[w]-back[w]
        if omit<0 or exact_sum!=lexc[w] or sum(Decimal(words[x][1]) for x in forms)!=Decimal(lex[w][1]):raise ValueError("source head mass does not reproduce approved count")
        lower=max(0,source[w]-omit)
        if lower<=0:raise ValueError("no defensible lowercase occurrence lower")
        out[w]=dict(single_noun_dictionary="https://dle.rae.es/"+("audici%C3%B3n" if w=="audición" else w),
           raw_exact_lowercase_surface_tokens=source[w],raw_folded_surface_tokens=under[w],words_removed_on_cleaning=omit,
           cleaned_contribution_by_form=[[x,words[x][0],back[x],str(words[x][1])] for x in forms],
           approved_lemma_rows=[lex[w][0],lexc[w],str(lex[w][1])],lowercase_noun_surface_floor_research_only=lower,
           candidate_lexical_IPM_bound=[float(ipm(lower)),float(lex[w][1])],sense_IPM_assigned=False,
           proof_status="mass_reconciled_across_wordform_and_lemma_tables_for_review")
    ar=work/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz"
    import gzip
    prior={x["word"]:x for x in map(json.loads,gzip.open(ar,"rt",encoding="utf-8")) if x["language"]=="es"}
    for w,q in out.items():
        obs=[{"source":x["source"],"ipm":q["candidate_lexical_IPM_bound"] if x["source"]==SOURCE else x["ipm"]}
             for x in prior[w]["ipm_by_source"]]
        q["prior_F"]=prior[w]["F"]
        q["potential_F_if_wordform_contributors_independently_bound"]=recalc(obs,cfg)[0]
    missing=source.get("audicionar")
    meaning={"original_exact_lowercase_form_count":missing,"under_wordform_min100":missing<100 if missing is not None else None,
      "literal_form_in_cleaned_min100":("audicionar" in words),"in_approved_lemma_table":"audicionar" in lex,
      "an_absence_is_not_an_IPM_zero":True}
    receipt=dict(raw_wordforms=len(source),pre_lemmatization_rows=len(back),approved_lemma_rows=len(lexc),original_raw_count=sum(source.values()),
        shared_exact_integer_denominator=DEN,pre_wordforms_min_count=min(back.values()),all_wordform_rows_independently_reconcile=True,approved_lemma_individual_round_trip_delta=dict(delta),
        raw_archive_sha256=RAW,normalized_wordform_table_sha256=MIN,approved_lemma_table_sha256=digest(locked),
        profiled_words=out,audicionar_truncation_diagnostic=meaning,
        positive_lexical_frequency_integrated=False,production_changed=False)
    (work/"stanza-spanish-wordform-mass-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","repo","raw","filtered"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.raw,a.filtered)
