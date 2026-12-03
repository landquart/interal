"""Check the strongest documented new Spanish valor contender without automatic admission."""
from argparse import ArgumentParser
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP
import gzip,json
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from inventory_model_frequency_scopes import digest,dump
from recover_corpes_original_lemma_pos import PIN,read_loci,SID
from recover_corpus_pos_strata import read_es,PINS
from review_frequency_model_frontier import recalc
from expand_spanish_auditor_and_valor_horizons import fold
RAE="https://dle.rae.es/valorar"
LIF="es/lifcach_1.1_all.lemma.cleaned_ipm6.json"
Q=Decimal(".000001")
def run(work,repo,corpes,lif):
    if (digest(corpes),digest(lif))!=(PIN,PINS["es"]):raise ValueError("original graded version mismatch")
    proof=json.loads((work/"es-documented-competitive-horizons-receipt.json").read_text())
    raw=gzip.decompress((work/"es-documented-competitive-horizons.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=proof["output_sha256"]:raise ValueError("candidate ledger changed")
    scope=[x for x in map(json.loads,raw.splitlines()) if x["root"]=="val" and x["word"]=="valorar"]
    if len(scope)!=1 or scope[0]["known_exact_membership_scope"] or not any(a["direct_lexical_connection_in_this_etymology"] for a in scope[0]["linked_original_articles"]):
        raise ValueError("expected RAE outsider not found")
    con={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if x["language"]=="es"}
    exact={};candidate=defaultdict(list)
    for source in con:
        table=json.loads((repo/"frequency lists"/source).read_text(),parse_float=Decimal)
        for rank,entry in table.items():
            for w,x in entry.items():
                if fold(w)=="valorar":candidate[source].append((w,rank,Decimal(x)))
    original,_=read_loci(corpes)
    raw=[x for x in original["valorar"] if x[1]=="V"]
    if len(raw)!=1:raise ValueError("one published CORPES verb expected")
    cp,=[x for x in candidate[SID] if x[0]=="valorar"]
    if sum(x[3] for x in original["valorar"])!=cp[2]:raise ValueError("CORPES aggregate mismatch")
    exact[SID]=(float(raw[0][3]),[raw[0][0],raw[0][1],raw[0][2]])
    source_rows=list(read_es(lif,{"valorar"}))
    ty=[x for x in source_rows if x[3]=="V"]
    r=[x for x in candidate[LIF] if x[0]=="valorar"]
    if len(ty)==len(r)==1 and sum(q[4] for q in source_rows).quantize(Q,rounding=ROUND_HALF_UP)==r[0][2]:
        exact[LIF]=(float(ty[0][4].quantize(Q,rounding=ROUND_HALF_UP)),[ty[0][0],ty[0][1],ty[0][3]])
    obs=[]
    for source in con:
        d=candidate[source];lo=0;hi=max((float(q[2]) for q in d if q[0]=="valorar"),default=None)
        if any(x[0]!="valorar" for x in d):hi=None
        if source in exact:lo=hi=exact[source][0]
        obs.append(dict(source=source,ipm=[lo,hi]))
    f,w=recalc(obs,con)
    alt=next(q for q in map(json.loads,gzip.decompress((work/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz").read_bytes()).splitlines()) if q["word"]=="valor")
    compare="strictly_cannot_overtake_archived_valor" if f[1]<alt["F"][0] else "overlap_or_unresolved"
    evidence=dict(word="valorar",historical_family="et11:family:val",documented_first_pivot="valōrem",
      public_dictionary=RAE,relative_formation="From valor, with the later native verb formation.",
      observing_complete_indices=False,independent_before_rank=True,lexeme_F=f,source_IPMs=obs,
      weighted_IPM=w,exact_typed_sources=exact,archive_incumbent_valor_F=alt["F"],
      relative_competition=compare,new_normative_membership_awarded=False,production_changed=False)
    (work/"es-valorar-new-competitor-proof.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(evidence,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo","corpes","lif"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.corpes,a.lif)
