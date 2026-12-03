#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$PWD"
BASE=../interal641/snapshot/base.sqlite
MEMBER=../interal642/experimental-evidence.sqlite
REPO=../interal641/repo/associativvordes
ED=../interal641/kaikki
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
TLFI=${INTERAL643_TLFI_CACHE:-/tmp/interal-cnrtl}
IT_INDEX=${INTERAL643_PINNED_OPUS_IT18_INDEX:-/tmp/interal-it-2018-sparse-index.zip}
WHEEL=raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl
python verify_structura_independent_historical_branches.py --work . --ls "$LEWIS" --member "$MEMBER" --cache "$TLFI"
if [[ "${INTERAL643_REUSE_SIGNED_STRUCT_FREQUENCY:-0}" == 0 ]]; then
python bind_tlfi_full_French_original_lexeme_counts.py --work . --base "$BASE" --repo "$REPO" --native "$ED/fr.gz" --struct-history > /tmp/interal643-struct-F-0.log 2>&1 &
F0=$!
python bind_italian_treccani_corpus_lanes.py --work . --base "$BASE" --repo "$REPO" --morph it-morph/official.tgz --mod "$ED/it.gz" --native ../review-inputs/stage641-native-sources/it-native.gz --struct-history > /tmp/interal643-struct-F-1.log 2>&1 &
F1=$!
python bind_remaining_three_language_typed_frontier.py --work . --base "$BASE" --repo "$REPO" --ed "$ED" --cache "${INTERAL643_DUDEN_NOUN_CACHE:-/tmp/interal643-frontier58-duden}" --struct-history > /tmp/interal643-struct-F-2.log 2>&1 &
F2=$!
python bind_russian_vasmer_frequency_lanes.py --work . --base "$BASE" --repo "$REPO" --native "$ED/ru.gz" --struct-history > /tmp/interal643-struct-F-3.log 2>&1 &
F3=$!
if [[ "${INTERAL643_REPLAY_STRUCT_BNC:-1}" == 1 ]]; then
  python bind_bnc_document_verified_per_word_strata.py --work . --base "$BASE" --repo "$REPO" --raw raw-bnc/bnc-clean2.tsv --old raw-bnc/bnc-doc.num.xz --xml raw-bnc/BNC-XML-2554.zip --wheel "$WHEEL" --native "$ED/en.gz" --supplement-disjoint --struct-history
fi
for job in "$F0" "$F1" "$F2" "$F3"; do wait "$job"; done
fi
bash replay_checkpoint29.sh
cache_args=()
if [[ -n "${INTERAL643_VERIFIED_ADJACENCY_CACHE:-}" ]]; then
    cache_args+=(--adjacency-cache "$INTERAL643_VERIFIED_ADJACENCY_CACHE")
fi
python audit_transitive_documented_neighbors.py --work . --editions "$ED" --overlay-receipt ../interal642/six-edition-head-reopening-receipt.json --lewis "$LEWIS" "${cache_args[@]}"
direct=$(mktemp -d "$ROOT/../.reverse61.XXXXXX")
union=$(mktemp -d "$ROOT/../.union61.XXXXXX")
trap 'rm -rf -- "$direct" "$union"' EXIT
ln -s "$ROOT/integrated-reviewed-bindings.jsonl.gz" "$direct/"
python scan_all_documented_model_neighbors.py --work "$direct" --base "$BASE" --overlay "$MEMBER" --editions "$ED" "${cache_args[@]}"
for f in transitive-documented-model-neighbors{.jsonl.gz,-receipt.json} integrated-reviewed-bindings.jsonl.gz model-frequency-frontier-priorities.jsonl.gz; do
    ln -s "$ROOT/$f" "$union/"
done
python merge_documentary_frontier_universe.py --work "$union" --base "$BASE" --member "$MEMBER" --direct "$direct"
python bound_reverse_documentary_neighbors.py --work "$union" --repo "$REPO"
for suffix in .jsonl.gz -receipt.json; do
    cp "$union/all-documented-model-reverse-neighbors$suffix" "expanded-documentary-model-search$suffix"
    cp "$union/outside-model-neighbor-spelling-bounds$suffix" "expanded-outside-model-neighbor-spelling-bounds$suffix"
done
python plan_model_frequency_evidence_resolution.py --work . --repo "$REPO"
python bind_original_french_book_spelling_caps.py --work . --repo "$REPO" --original Lexique383-original.tsv
python audit_wacky_open_competitor_exact_spellings.py --work . --repo "$REPO" --raw wacky
python audit_waC_candidate_attested_alias_closure.py --work . --ed "$ED"
python score_original_wacky_alias_spelling_envelopes.py --work . --repo "$REPO" --raw wacky
python audit_italian_external_clitic_forms.py --work . --ed "$ED" --morph it-morph/official.tgz
python verify_independent_validation_preflight_metadata.py --work . --current ../Interal_6.4_independent_review_v2.zip --previous ../review-inputs/Interal_independent_validation_review_packet.zip --repo "$(dirname "$REPO")"
python trace_spanish_audientia_older_competitor.py --work . --repo "$REPO"
python assess_cross_source_model_frontier.py --work .
python audit_model_index_acceptance_status.py --work . --base "$BASE" --member "$MEMBER" --repo "$(dirname "$REPO")"
if [[ -n "${INTERAL643_VERIFIED_BASELINE68:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE68" --baseline-commit 80a1dd2e2d3deed8954bb3eb77aa379a66f3932d
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE64:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE64" --baseline-commit 5a719b430989f37e89536976f4ed5380d73e7fa4
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE70:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE70" --baseline-commit c6a397f8d26bea9ae677f951842b45c19ebf3eb9
fi
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
python inventory_stage643_exact_remaining_work.py --work .
python compare_owner_registry_snapshot_to_verified_models.py --work . --base "$BASE" --owner '../review-inputs/Interal_180_etap02_final подправлено.docx'
if [[ "${INTERAL643_DEFER_UPDATED_TESTS:-0}" == 0 ]]; then
    python -m unittest test_model_frequency_643.py
fi
