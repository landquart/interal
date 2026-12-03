"""Check a strictly scoped noun frequency floor only after whole original source replay."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from review_frequency_model_frontier import recalc
from inventory_model_frequency_scopes import digest
def go(w,repo,edition):
    SRC=f"es/hermit_{edition}_es_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json"
    name=f"opus{edition}-es-title-exact"+("-strict" if edition=="2018" else "")+"-replay-receipt.json"
    raw=(w/name).read_bytes()
    a=json.loads(raw)
    if edition=="2018" and (not a["strict_contexts_no_intervening_xml_tags_or_bytes"]
        or a["ETag"]!='"034fc7728df04efc34304cdd320f47a6"' or a["batches"]!=190):
        raise ValueError("not the fully pinned, adjacent-token-only corpus replay")
    if not a["complete_archive"] or a["selected_film_title_directories"]!={"2016":76142,"2018":91738}[edition]:
        raise ValueError("full original XML collection was not read")
    r=json.loads((w/"hermit-lookup-final-filter-provenance-receipt.json").read_text())
    h=gzip.decompress((w/"hermit-lookup-final-filter-provenance.jsonl.gz").read_bytes())
    if sha256(h).hexdigest()!=r["output_sha256"]:raise ValueError("mismatched recorded scala")
    x,=[z for f in h.splitlines() if (z:=json.loads(f))["source"]==SRC]
    if not x["byte_identical_uncleaned"]:raise ValueError("published word-form route not reconstructed")
    independent=x["heads"]["valor"]
    if independent["historical_intermediate"][-1]!=independent["approved_cleaned"][-1] or len(independent["original_contributors"])!=1:
        raise ValueError("inconsistent exact lexical ortho")
    official=independent["original_contributors"][0][-1]
    cardinal=a["candidate_noun_context_counts"].get("el",0)
    # Only the conservative definite-article context, not every lowercase
    # token or recognition by punctuation-generic corpus statistics.
    counts=a["approved_raw_wordform_control_counts"]
    if set(counts)!={"de","que","no","la","el","y","yo","fiesta","cielo","valor","valores","valorar","audicionar"}:
        raise ValueError("control census differs")
    agreeing=sum(z[0]==z[1] for z in counts.values())
    if agreeing!=a["control_rows_matching_original"]:raise ValueError("corpus replay receipt inconsistent")
    same=agreeing==len(counts)
    if counts["valor"][1]!=official:raise ValueError("original package reading drift")
    conf={z["id"]:z for z in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/SRC)!=conf[SRC]["sha256"]:raise ValueError("frozen source byte drift")
    y,=[x for x in map(json.loads,gzip.open(w/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz","rt")) if x["word"]=="valor"]
    b=json.loads((w/"es-valorar-new-competitor-proof.json").read_text());old=b["lexeme_F"][1]
    base=y["ipm_by_source"];den=x["original_actual_denominator"]
    def F(m):
        q=[dict(source=z["source"],ipm=[m*1_000_000/den,z["ipm"][1]] if z["source"]==SRC else z["ipm"]) for z in base]
        return recalc(q,conf)[0]
    begin,end=0,official+1
    while begin+1<end:
        m=(begin+end)//2
        if F(m)[0]>old:end=m
        else:begin=m
    exact=bool(same and counts["valor"]==[official,official] and 0<cardinal<=official)
    bounds=F(cardinal) if cardinal>0 and cardinal<=official else None
    approved_hi,=[z["ipm"][1] for z in base if z["source"]==SRC]
    spelling_hi=float(independent["approved_cleaned"][-1])
    # If any control fails, the count stays research-only and is never an IPM input.
    result={"word":"valor","archive_id":"12386","lexeme":y["lexeme"],"sense":y["sense"],"source":SRC,
         "source_release_receipt":name,"source_release_receipt_sha256":sha256(raw).hexdigest(),
         "literal_common_noun_gate":"lowercase valor immediately after el in original subtitle token stream",
         "within_xml_token_sequence_no_boundary":edition=="2018",
         "historical_denominator":den,"approved_exact_spelling_source_hi":spelling_hi,
         "actual_lexical_source_IPM":[cardinal*1_000_000/den,approved_hi] if exact else None,
         "named_xml_archive_exact_normalized_count_reproduced":exact,"observed_original_singular_control":counts["valor"],
         "covered_control_rows":len(counts),"matched_control_rows":a["control_rows_matching_original"],
         "demonstrated_possible_noun_contexts":cardinal,
         "minimum_confirming_noun_contexts_needed_for_strict_F_order":end,
         "actual_comparative_frequency_change_allowed":exact,
         "proposed_F_if_exact_source_scope_closed":bounds,"current_approved_archival_F":F(0),
         "current_external_valorar_upper_F":old,
         "research_only_original_scope_mismatch":not exact,
         "strictly_dominates_verified_external_scope":bool(exact and bounds[0]>old),"full_model_pool_closed":False,"production_changed":False}
    out="valor-original-subtitle-noun-floor-receipt.json" if edition=="2016" else "valor-original-subtitle-noun-floor-2018-receipt.json"
    (w/out).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--edition",choices=["2016","2018"],default="2016")
    a=p.parse_args();go(a.work,a.repo,a.edition)
