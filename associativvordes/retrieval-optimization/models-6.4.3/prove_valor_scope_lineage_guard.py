"""Distinguish stable per-title sample evidence from old frequency-source identity."""
from argparse import ArgumentParser
from datetime import date
import json
from pathlib import Path

FREQUENCY_FILE_PREFIX="https://github.com/hermitdave/FrequencyWords/commit/"
FIRST_COUNTS={
 "2016":{"git_packet":"b4618471a851365c64a5f81a6bf3990fdc72ab00","initial_public_count_date":"2016-08-16",
         "official_xml_mirror_distribution_date":"2018-04-01"},
 "2018":{"git_packet":"bd9e23103f0a7f89b4c604ecf8638e6f62ee0211","initial_public_count_date":"2019-02-14",
         "official_xml_mirror_distribution_date":"2019-01-02"},
}
def run(w):
    raw=json.loads((w/"opus2016-es-title-single-title-replay-receipt.json").read_text())
    higher=json.loads((w/"valor-original-subtitle-noun-floor-receipt.json").read_text())
    if raw["unique_film_title_has_one_available_XML_total"]!=38741 or not raw["counting_only_title_directories_with_single_subtitle_file"]:
        raise ValueError("wrong frozen single-file subset")
    lower=raw["candidate_noun_context_counts"]["el"]
    min_noun=higher["minimum_confirming_noun_contexts_needed_for_strict_F_order"]
    archive={}
    for y,k in FIRST_COUNTS.items():
        archive[y]={**k,"history_url":FREQUENCY_FILE_PREFIX+k["git_packet"],
          "mirror_packaging_predates_generation":date.fromisoformat(k["official_xml_mirror_distribution_date"])<=date.fromisoformat(k["initial_public_count_date"]),
          "filename_date_does_not_prove_byte_identity":True}
    receipt=dict(order_invariant_sample_documents=raw["selected_film_title_directories"],
      globally_single_xml_directories=raw["unique_film_title_has_one_available_XML_total"],
      order_invariant_el_valor_contexts=lower,minimum_verified_contexts_for_strict_comparison=min_noun,
      order_invariant_conditional_margin=lower-min_noun,
      exact_older_subtitle_corpus_version_validated=False,used_to_change_approved_frequency=False,
      official_release_source_provenances=archive,production_changed=False)
    (w/"valor-single-title-original-scope-guard-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
