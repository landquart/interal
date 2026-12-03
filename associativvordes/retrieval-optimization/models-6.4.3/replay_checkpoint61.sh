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
python verify_known_classical_prefix_direct_archive_cases.py --work .
python bind_remaining_three_language_typed_frontier.py --work . --base "$BASE" --repo "$REPO" --ed "$ED" --cache "${INTERAL643_DUDEN_NOUN_CACHE:-/tmp/interal643-frontier58-duden}" --prefix
python bind_russian_vasmer_frequency_lanes.py --work . --base "$BASE" --repo "$REPO" --native "$ED/ru.gz" --prefix
python bind_italian_treccani_corpus_lanes.py --work . --base "$BASE" --repo "$REPO" --morph it-morph/official.tgz --mod "$ED/it.gz" --native ../review-inputs/stage641-native-sources/it-native.gz --prefix
python bind_bnc_document_verified_per_word_strata.py --work . --base "$BASE" --repo "$REPO" --raw raw-bnc/bnc-clean2.tsv --old raw-bnc/bnc-doc.num.xz --xml raw-bnc/BNC-XML-2554.zip --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --native "$ED/en.gz" --strict-prefix
python reconcile_serial_history_and_sense_specific_French_sources.py --work . --cache "$TLFI" --lewis "$LEWIS"
python verify_french_full_tlfi_classical_paths.py --work . --base "$BASE" --lewis "$LEWIS"
python bind_tlfi_full_French_original_lexeme_counts.py --work . --base "$BASE" --repo "$REPO" --native "$ED/fr.gz"
python bind_tlfi_full_French_original_lexeme_counts.py --work . --base "$BASE" --repo "$REPO" --native "$ED/fr.gz" --reconciled
python replay_italian_original_subtitle_predicate_frontier.py --work . --index "$IT_INDEX" --wordforms opensubtitles/2018-it.txt
python bind_italian_original_subtitle_frontier_noun_strata.py --work . --base "$BASE" --repo "$REPO" --pkg es-wordlist-original/hermit_frequency_json_ipm6_package.zip --wheel "$WHEEL" --src opensubtitles --native "$ED/it.gz" --morph it-morph/official.tgz --predicate
python bind_bnc_document_verified_per_word_strata.py --work . --base "$BASE" --repo "$REPO" --raw raw-bnc/bnc-clean2.tsv --old raw-bnc/bnc-doc.num.xz --xml raw-bnc/BNC-XML-2554.zip --wheel "$WHEEL" --native "$ED/en.gz" --serial-source --member "$MEMBER"
bash replay_checkpoint29.sh
python audit_transitive_documented_neighbors.py --work . --editions "$ED" --overlay-receipt ../interal642/six-edition-head-reopening-receipt.json --lewis "$LEWIS"
direct=$(mktemp -d "$ROOT/../.reverse61.XXXXXX")
union=$(mktemp -d "$ROOT/../.union61.XXXXXX")
trap 'rm -rf -- "$direct" "$union"' EXIT
ln -s "$ROOT/integrated-reviewed-bindings.jsonl.gz" "$direct/"
python scan_all_documented_model_neighbors.py --work "$direct" --base "$BASE" --overlay "$MEMBER" --editions "$ED"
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
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
python inventory_stage643_exact_remaining_work.py --work .
python compare_owner_registry_snapshot_to_verified_models.py --work . --base "$BASE" --owner '../review-inputs/Interal_180_etap02_final подправлено.docx'
python -m unittest test_model_frequency_643.py
