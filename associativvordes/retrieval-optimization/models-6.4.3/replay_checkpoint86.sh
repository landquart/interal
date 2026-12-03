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
if [[ "${INTERAL643_REUSE_SIGNED_PARAPHRASE_PROOFS:-0}" == 0 ]]; then
    python verify_primary_gloss_equivalence_from_recovery_queue.py --work . --fr-cache "$TLFI" --publisher-cache "${INTERAL643_PUBLISHER_SOURCE_CACHE:-/tmp/interal643-publisher73}"
    bash replay_frequency_documentary_packet.sh independent-primary-paraphrase-recoveries
fi
python apply_owner_model_resolution_20261203.py --work .
python normalize_abstineo_local_allomorphs.py --work . --lewis "$LEWIS"
if [[ "${INTERAL643_REUSE_SIGNED_OWNER_FREQUENCY:-0}" == 0 ]]; then
  bash replay_frequency_documentary_packet.sh owner-exact-model-decisions-20261203-formations
fi
if [[ "${INTERAL643_REUSE_SIGNED_TRECCANI_HISTORIES:-0}" == 0 ]]; then
    python verify_treccani_earliest_publisher_routes.py --work . --proposals "${INTERAL643_PRECENSUSED_TRECCANI_LEADS:-/tmp/interal643-latest-primary-pivot73}" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh treccani-exact-earlier-donor-role-recoveries
fi
if [[ "${INTERAL643_REUSE_SIGNED_PRINTED_AND_PUBLISHER_HEADS:-0}" == 0 ]]; then
    python audit_classical_source_presentation_gaps.py --work . --lewis "$LEWIS"
    python verify_printed_latin_segmentation_binding.py --work . --lewis "$LEWIS"
    python verify_pfeifer_exact_named_family_branches.py --work . --cache "${INTERAL643_PFEIFER_CACHE:-/tmp/interal-pfeifer-etym}" --lewis "$LEWIS"
    python verify_treccani_publisher_slug_gloss_recoveries.py --work . --cache "${INTERAL643_TRECCANI_ASCII_CACHE:-/tmp/interal643-publisher76}" --lewis "$LEWIS"
    for packet in verified-exact-printed-latin-head-recoveries pfeifer-independent-named-branch-recoveries treccani-primary-canonical-slug-branches; do
        bash replay_frequency_documentary_packet.sh "$packet"
    done
fi
if [[ "${INTERAL643_REUSE_SIGNED_INDEPENDENT_PREFIX_SOURCE_PROOFS:-0}" == 0 ]]; then
    python verify_independent_segmented_ancient_formations.py --work . --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh verified-independent-segmented-ancient-formations
fi
if [[ "${INTERAL643_REUSE_SIGNED_MEDIEVAL_COHORTS:-0}" == 0 ]]; then
    python verify_medieval_grouped_rescue_routes.py --work . --directory "${INTERAL643_DUCANGE_R14_DIRECTORY:?set exact preflighted Du Cange revision-14 directory}" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh medieval-independent-grouped-branch-recoveries
fi
if [[ "${INTERAL643_REUSE_SIGNED_GAFFIOT_COHORTS:-0}" == 0 ]]; then
    python verify_gaffiot_exact_recipient_branches.py --work . --source "${INTERAL643_PINNED_GAFFIOT1934_SOURCE:?set pinned A–F Gaffiot XML}" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh gaffiot1934-exact-recipient-branches
fi
if [[ "${INTERAL643_REUSE_SIGNED_GEORGES_COHORTS:-0}" == 0 ]]; then
    python verify_georges_exact_recipient_branches.py --work . --source "${INTERAL643_PINNED_GEORGES_FDB:?set pinned UZH Georges FDB}" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh georges1913-exact-recipient-branches
fi
if [[ "${INTERAL643_REUSE_SIGNED_ANGLONORMAN_COHORTS:-0}" == 0 ]]; then
    sources="${INTERAL643_LOCKED_ANGLONORMAN_SOURCES:?set exact Anglo-Norman/TLFi package}"
    python verify_anglo_norman_falconry_reclaim_scope.py --work . --entry "$sources/recleim.html" --georges "${INTERAL643_PINNED_GEORGES_FDB:?set pinned UZH Georges FDB}" --med "${INTERAL643_PINNED_MED_MAP:?set exact auxiliary MED map}" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh anglo-norman-falconry-exact-branches
    python audit_reclaim_competing_original_noun_token.py --work . --bnc raw-bnc/BNC-XML-2554.zip
    python verify_anglo_norman_vesture_native_suffix.py --work . --cache "$sources" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh anglo-norman-vesture-exact-neutral-branches
fi
if [[ "${INTERAL643_REUSE_SIGNED_MLW_COHORTS:-0}" == 0 ]]; then
    mlw="${INTERAL643_PINNED_MLW_PDF_DIRECTORY:?set exact BAdW PDF release directory}"
    python verify_mlw_exact_donor_cohorts.py --work . --folder "$mlw" --lewis "$LEWIS" --modern "$mlw/modern/dentale1.html"
    bash replay_frequency_documentary_packet.sh mlw-exact-medieval-recipient-branches
    python audit_mlw_english_corpus_tags.py --work . --bnc raw-bnc/BNC-XML-2554.zip
fi
if [[ "${INTERAL643_REUSE_SIGNED_MLW_AGENDA_COHORTS:-0}" == 0 ]]; then
    mlw="${INTERAL643_PINNED_MLW_PDF_DIRECTORY:?set exact BAdW PDF release directory}"
    python verify_mlw_agenda_recipient_nouns.py --work . --pdf "$mlw/mlw-01.pdf" --member "$MEMBER" --lewis "$LEWIS" --treccani "$mlw/modern/treccani-agenda.html"
    bash replay_frequency_documentary_packet.sh mlw-agenda-exact-lexical-noun-branches
fi
if [[ "${INTERAL643_REUSE_SIGNED_NGML_COHORTS:-0}" == 0 ]]; then
    pdf="${INTERAL643_PINNED_NGML_MA_PDF:?set exact Glossaria NGML Ma PDF edition}"
    python verify_ngml_manutenere_exact_compound.py --work . --pdf "$pdf" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh ngml-exact-manutenere-recipient-branches
    python audit_ngml_maintain_exclusive_verbal_frequency.py --work . --bnc raw-bnc/BNC-XML-2554.zip --repo "$REPO"
fi
if [[ "${INTERAL643_REUSE_SIGNED_DICTARE_COHORTS:-0}" == 0 ]]; then
    python verify_classical_dictare_exact_recipient_verbs.py --work . --gaffiot "${INTERAL643_PINNED_GAFFIOT1934_SOURCE:?set pinned A–F Gaffiot XML}" --lewis "$LEWIS" --member "$MEMBER"
    bash replay_frequency_documentary_packet.sh classical-dictare-exact-recipient-verbs
    python audit_dictare_exclusive_verbal_frequency.py --work . --bnc raw-bnc/BNC-XML-2554.zip --repo "$REPO"
fi
if [[ "${INTERAL643_REUSE_SIGNED_PRIMARY_GLOSS_DE_RU:-0}" == 0 ]]; then
    python verify_bilingual_primary_editor_gloss_slots.py --work . --source "${INTERAL643_PINNED_PRIMARY_GLOSS_DE_RU_DIRECTORY:?set pinned Duden and Gramota captures}" --lewis "$LEWIS"
    bash replay_frequency_documentary_packet.sh independent-german-russian-primary-gloss-branches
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
freq_cache_args=()
if [[ -n "${INTERAL643_PINNED_FREQUENCY_SPELLING_CACHE:-}" ]]; then
    freq_cache_args+=(--spelling-cache "$INTERAL643_PINNED_FREQUENCY_SPELLING_CACHE")
fi
python bound_reverse_documentary_neighbors.py --work "$union" --repo "$REPO" "${freq_cache_args[@]}"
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
python verify_french_independent_prefix_outside_competitors.py --work . --fr "$ED/fr.gz"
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
if [[ -n "${INTERAL643_VERIFIED_BASELINE71:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE71" --baseline-commit 63b87862344cc75d735e672d7c8afca70cac4821
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE72:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE72" --baseline-commit 6596167c692819c4fbcb9db10705c0201be92587
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE74:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE74" --baseline-commit 85a68464c58e3274bf48e43bbc99cc1be80ddcb2
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE75:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE75" --baseline-commit 6b78573651ccbddd19e8270bf4c1ce1888520aa1
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE76:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE76" --baseline-commit 94a448ebf6cfa18b07fb4d37e88a3ee0b4da7534
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE77:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE77" --baseline-commit f006bf06d92a517acc83887014e74e1fc2c834ab
fi
python compile_strict_rank_evidence_worklist.py --work .
if [[ -n "${INTERAL643_VERIFIED_BASELINE78:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE78" --baseline-commit cb76139c7d4eec770d6f1f2ec7783b188d978a60
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE79:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE79" --baseline-commit d976fc6ef02aa4df99eabfe3d0bc545f80331d9a
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE80:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE80" --baseline-commit 126c5382f36ceeed959535be74649cee9d51aeea
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE81:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE81" --baseline-commit 89a570ed32dfaed2878bbcc2b41005e0a8826611
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE82:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE82" --baseline-commit 63c94db01cf5f1f983e82b27cb2490390cc66579
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE83:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE83" --baseline-commit 05af70ad9cad361480ef20e653305f2679c55bd6
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE84:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE84" --baseline-commit 6a4fd6e7e062082f4e927ed0444e94fd0af831d7
fi
if [[ -n "${INTERAL643_VERIFIED_BASELINE85:-}" ]]; then
  python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE85" --baseline-commit 1e3c1119a7cc2454c6a7c063e49979c190db6fc5
fi
python verify_blank_independent_annotator_packet.py --work .
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
python inventory_stage643_exact_remaining_work.py --work .
python audit_remaining_earliest_source_paths.py --work . --member "$MEMBER"
python rank_one_slot_legacy_gloss_recovery.py --work . --member "$MEMBER" --lewis "$LEWIS"
python compare_owner_registry_snapshot_to_verified_models.py --work . --base "$BASE" --owner '../review-inputs/Interal_180_etap02_final подправлено.docx'
python audit_exact_bilingual_paraphrase_witnesses.py --work . --dictionary "$ED/en.gz"
if [[ -n "${INTERAL643_DUCANGE_R14_DIRECTORY:-}" ]]; then
    python audit_ducange_exact_absent_classical_donors.py --work . --directory "$INTERAL643_DUCANGE_R14_DIRECTORY" --lewis "$LEWIS"
fi
python prioritize_batch_blocker_resolution.py --work .
if [[ "${INTERAL643_DEFER_UPDATED_TESTS:-0}" == 0 ]]; then
    python -m unittest test_model_frequency_643.py
fi
