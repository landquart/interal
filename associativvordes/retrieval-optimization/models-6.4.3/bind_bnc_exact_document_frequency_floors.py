"""Bind only positive grammar counts in fully reconciled same-document lexical inventories."""
from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal,ROUND_DOWN
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load
from audit_original_bnc_transformation import DEN,SID
from review_frequency_model_frontier import recalc
import json

# These refer to the lexical entry across ordinary senses, never one archived
# gloss, and are checked with an independent present-day published dictionary.
CAMB="https://dictionary.cambridge.org/dictionary/english/"
OXF="https://www.oxfordlearnersdictionaries.com/definition/english/"
SCOPE={
 "contribution":("SUBST",CAMB+"contribution"),"distribution":("SUBST",CAMB+"distribution"),
 "extension":("SUBST",CAMB+"extension"),"extensive":("ADJ",OXF+"extensive"),
 "intention":("SUBST",CAMB+"intention"),"opposition":("SUBST",CAMB+"opposition"),
 "mental":("ADJ",OXF+"mental"),
}
def go(w,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("frozen archival scope changed")
    selected={a["word"]:a for a in load(w,"english-gcide-attested-first-models","output_sha256") if a["word"] in SCOPE}
    bnc={a["word"]:a for a in load(w,"bnc-gcide-priority-contributor-replay","output_sha256")}
    r=load(w,"bnc-all-lexical-word-identical-document-controls","output_sha256")
    controls=json.loads((w/"bnc-all-lexical-word-identical-document-controls-receipt.json").read_text())
    if set(controls["quarantined_literal_words"])!={"apos","amp","doc","quot"} or len({a["document"] for a in r})!=len(r):
        raise ValueError("invalid legacy metadata gate or duplicate original document")
    cfg={q["id"]:q for q in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    fpath=repo/"frequency lists"/SID
    if digest(fpath)!=cfg[SID]["sha256"]:raise ValueError("approved list changed")
    out=[]
    with sql(base) as d:
        for word,(pos,link) in sorted(SCOPE.items()):
            q=selected[word]; route=bnc[word]
            if q["pos"]!={"SUBST":"N","ADJ":"ADJ"}[pos] or route["status"]!="published_total_only_without_identical_contributor_counts":
                raise ValueError("source membership or original head preimage unresolved")
            source={f:n for _,f,n in route["original_raw_contributors"]}
            matched=Counter(); all_targets=Counter(); loci=[]
            for doc in r:
                if not doc["fully_matching_word_multiset"]:continue
                here={}
                for form,rows in doc["positive_target_grammar_counts"].items():
                    if form not in source:continue
                    # Reserve untagged, homographic and mismatched POS tokens.
                    all_targets[form]+=sum(n for _,_,n in rows)
                    upper=sum(n for head,p,n in rows if head==word and p==pos)
                    if upper: matched[form]+=upper;here[form]=upper
                if here:loci.append([doc["document"],here])
            if any(not 0<z<=all_targets[f]<=source[f] for f,z in matched.items()):
                raise ValueError("duplicated or nonapproved spelling contributor")
            count=sum(matched.values())
            if not count:continue
            lower=(Decimal(count)*1_000_000/DEN).quantize(Decimal(".000001"),rounding=ROUND_DOWN)
            exact_total=Decimal(route["printed_IPM"])
            if lower>exact_total:raise ValueError("lexical floor is not a subset of exact published spelling")
            old,=d.execute("SELECT payload FROM spelling_frequency WHERE language='en' AND word=? AND mode='exact'",(word,)).fetchone()
            obs=[]
            for z in json.loads(old)["observations"]:
                s=z["source"];hi=z["upper_IPM"] if not any(t["match"]!="exact" for t in z["hits"]) else None
                if s==SID:
                    candidates=[Decimal(str(t["ipm"])) for t in z["hits"] if t["match"]=="exact" and t["spelling"]==word]
                    if candidates!=[exact_total]:raise ValueError("BNC approved preimage differs from frozen record")
                obs.append(dict(source=s,ipm=[float(lower) if s==SID else 0,hi]))
            f,ipm=recalc(obs,cfg)
            out.append(dict(scope=q["archive_id"],language="en",family=q["family"],word=word,lexeme=q["lexeme"],sense=q["sense"],
                first_component=q["first_component"],model=q["stable_model"],F=f,weighted_ipm=ipm,ipm_by_source=obs,
                public_native_dictionary=link,exact_fingerprinted_document_loci=loci,count_by_exact_approved_raw_form=dict(matched),
                bnc_independent_grammar_lower_typed_count=count,original_actual_normalizer=DEN,
                sense_frequency_assigned=False,full_source_frequency_assigned=False,model_pool_closed=False,production_changed=False))
    p=dict(english_lexeme_lower_bounds=len(out),exact_document_lexical_bags=controls["complete_multiset_matches"],
           full_original_source_reallocated=False,monolingual_corpus_lookup_only=True,
           output_sha256=dump(w/"bnc-original-document-lexical-floors.jsonl.gz",out),production_changed=False)
    (w/"bnc-original-document-lexical-floors-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,[(a["word"],a["bnc_independent_grammar_lower_typed_count"],a["F"]) for a in out],flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();go(a.work,a.base,a.repo)
