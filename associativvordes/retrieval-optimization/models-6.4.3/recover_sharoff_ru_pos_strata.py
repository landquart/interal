"""Reconcile original Russian POS counts with the frozen approved spelling IPM.

A POS observation is neither an exact lexeme allocation nor a sense allocation.
Do not guess corrections for unreconciled words or supply zero for missing words.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_HALF_UP
import json
import lzma
from pathlib import Path
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql

SOURCE_PAGE="https://ssharoff.github.io/frqc/#russian"
RUWAC_TAGSET="https://ssharoff.github.io/publications/2011-dialog-sharoff-nivre.pdf#page=6"
SOURCES={
 "rnc":dict(stem="rnc-orig.out.lpos-clean2-biwt",
   approved="rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json",
   sha256="5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827",
   denominator=64241339,expected_literal_reconciliation=52379,
   tags={"noun":"s","verb":"v","adj":"a","adv":"a"},merged_adjective_adverb=True),
 "ruwac":dict(stem="ruwac.out.gz.lpos-clean2-biwt",
   approved="ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json",
   sha256="200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6",
   denominator=1464816263,expected_literal_reconciliation=158437,
   tags={"noun":"n","verb":"v","adj":"a","adv":"r"},merged_adjective_adverb=False)
}
RUWAC_CORPUS_TAGS=frozenset("navmprsciq")
UNIT=Decimal("0.000001")

def ipm(count,denominator):
    return Decimal(count)*1_000_000/Decimal(denominator)

def rounded_ipm(count,denominator):
    return ipm(count,denominator).quantize(UNIT,rounding=ROUND_HALF_UP)

def reconcile_aggregate(rows,target,denominator,accept_documented_ruwac_tags=False):
    if target is None:return "no_approved_literal_spelling",None
    if not rows:return "no_literal_original_row",None
    total=sum(n for _,_,n in rows)
    if rounded_ipm(total,denominator)==target:return "all_literal_positive_rows",total
    if accept_documented_ruwac_tags:
        restricted=sum(n for _,t,n in rows if t in RUWAC_CORPUS_TAGS)
        if 0<restricted<total and rounded_ipm(restricted,denominator)==target:
            return "documented_ruwac_tag_rows",restricted
    return "unreconciled_approved_aggregate",None

def read_rows(path,wants):
    rows=defaultdict(list); count=0
    with lzma.open(path,"rt",encoding="utf8") as file:
        for ln,entry in enumerate(file,1):
            lemma,raw,_adjusted,_clipped,_doc=entry.rstrip("\r\n").split("\t")
            word,sep,tag=lemma.rpartition("_"); count+=1
            if sep and word in wants:
                rows[word].append((ln,tag,int(raw)))
    return rows,count

def approved_values(path):
    out={}
    vals=json.loads(path.read_text(),parse_float=Decimal,parse_int=Decimal)
    for rank,line in vals.items():
        for word,x in line.items():
            if word in out:raise ValueError(f"duplicate approved word: {word}")
            out[word]=(rank,x)
    return out

def allocate(key,source,rows,ref,pos):
    coverage,total=reconcile_aggregate(rows,ref,source["denominator"],key=="ruwac")
    tag=source["tags"][pos]
    raw=[(line,t,n) for line,t,n in rows if t==tag]
    count=sum(n for _,_,n in raw)
    if total is None:state=coverage
    elif not count:state="requested_tag_unobserved_in_literal_rows"
    elif source["merged_adjective_adverb"] and pos in {"adj","adv"}:
        state="merged_adjective_adverb_bin_only"
    elif count<total:state="narrower_tag_observation"
    else:state="all_reconciled_frequency_at_requested_tag"
    return {
      "approved_aggregate_reconciliation":coverage,
      "reconciled_raw_count":total,
      "tag":tag,"source_status":state,"source_pos_rows":raw,
      "measured_tag_count":count if total is not None and count else None,
      "measured_tag_ipm":str(ipm(count,source["denominator"])) if total is not None and count else None,
      "standalone_lexeme_ipm_certified":False,"sense_ipm_certified":False
    }

def run(work,member,repo,original):
    if digest(member)!=MEMBER_LOCK:raise ValueError("archived scope digest differs")
    cases=[]
    with sql(member) as d:
        for row in d.execute("""SELECT x.archive_id,x.family,x.word,x.lexeme,x.sense,a.pos
          FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
          WHERE x.language='ru' AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')
          AND a.archive_status='confirmed' ORDER BY x.archive_id,x.lexeme,x.sense"""):cases.append(row)
    out=[]; receipts={}; tally=Counter()
    for key,source in SOURCES.items():
        path=original/(source["stem"]+".tsv.xz")
        if digest(path)!=source["sha256"]:raise ValueError("unexpected original source bytes")
        sid="ru/"+source["approved"]; cleaned=repo/"frequency lists"/sid
        current=approved_values(cleaned)
        rows,n=read_rows(path,set(current)|{r[2] for r in cases})
        agg=Counter(reconcile_aggregate(rows[w],p,source["denominator"],key=="ruwac")[0]
                    for w,(_,p) in current.items())
        if agg["all_literal_positive_rows"]!=source["expected_literal_reconciliation"]:
            raise ValueError(f"approved corpus cross-check drifted: {key}, {agg}")
        for aid,f,w,lex,sense,p in cases:
            if p not in source["tags"]:continue
            rank,ref=current.get(w,(None,None))
            outcome=allocate(key,source,rows[w],ref,p)
            tally[key,outcome["source_status"]]+=1
            out.append(dict(outcome,archive_id=aid,family=f,word=w,language="ru",lexeme_id=lex,sense_id=sense,
              grammatical_scope=p,approved_source_id=sid,approved_rank=rank,
              approved_exact_ipm=str(ref) if ref is not None else None))
        receipts[key]={"catalog":SOURCE_PAGE,"original_asset":"https://ssharoff.github.io/frqc/ru/"+path.name,
          "original_sha256":source["sha256"],"original_rows":n,"approved_sha256":digest(cleaned),
          "approved_entries":len(current),"aggregate_reconciliations":dict(agg),
          "unit":"first numeric column, raw occurrence count",
          "denominator_reconstructed_from_approved_weights":source["denominator"]}
    receipt={"sources":receipts,"ruwac_tag_definition":RUWAC_TAGSET,
      "scopes":len(out),"observations_by_source_and_status":[[k,s,n] for (k,s),n in sorted(tally.items())],
      "sha256_decompressed_jsonl":dump(work/"sharoff-ru-pos-scope-observations.jsonl.gz",out),
      "changed_approved_frequencies":False,"tag_count_is_lexeme_allocation":False,"production_changed":False}
    (work/"sharoff-ru-pos-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2,sort_keys=True),flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member","repo","original"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.repo,a.original)
