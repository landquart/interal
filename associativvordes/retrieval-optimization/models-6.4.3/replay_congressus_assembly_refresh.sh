#!/usr/bin/env bash
# Rebuild the experimental census only. No normative membership is changed.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$PWD
# In-place receipt files must not be interleaved by two refreshes.
exec 9>.stage643-replay.lock
flock -n 9 || { echo "Stage 6.4.3 refresh already owns this workspace" >&2; exit 75; }
P=../interal641/repo/associativvordes
B=../interal641/snapshot/base.sqlite
M=../interal642/experimental-evidence.sqlite
ED=../interal641/kaikki
L=../review-inputs/stage641-native-sources/lewis-short.xml
# Check explicitly opted-in optional source folders before rewriting receipts.
if [[ -n "${INTERAL643_SIGNED_STAGE11_ARCHIVE:-}" && ! -r "$INTERAL643_SIGNED_STAGE11_ARCHIVE" ]]; then
    echo "Missing signed stage 1.1 archive: $INTERAL643_SIGNED_STAGE11_ARCHIVE" >&2
    exit 66
fi
A="${INTERAL643_VERIFIED_ADJACENCY_CACHE:-${TMPDIR:-/tmp}/interal643-adjacency-cache}"
C="${INTERAL643_PINNED_FREQUENCY_SPELLING_CACHE:-${TMPDIR:-/tmp}/interal643-frequency-spelling-cache}"
D=$(mktemp -d "$ROOT/../.refresh-direct.XXXXXX")
U=$(mktemp -d "$ROOT/../.refresh-union.XXXXXX")
trap 'rm -rf -- "$D" "$U"' EXIT
python inventory_model_frequency_scopes.py --out . --base "$B" --membership "$M"
python assemble_exact_model_evidence.py --work . --base "$B" --member "$M"
if [[ ! -f raw-frequency-profiles-replayed.jsonl.gz ]]; then
    python replay_raw_ipm_sources.py --base "$B" --lock "$P/frequency-stage-4.7/source-lock.json" --source-root "$P/frequency lists" --out .
fi
python prioritize_model_ranking_blockers.py --work .
if [[ ! -f sanitas-fr-outer-horizon-profiles.jsonl.gz ]]; then
    python expand_complete_sanitas_fr_horizon.py --work . --base "$B" --member "$M" --repo "$P" --source ../review-inputs/stage641-native-sources/fr-native.gz
fi
# Separate subprocesses only read the frozen integrated snapshot; the outputs
# are kept in distinct paths. Wait for every fork before advancing the replay.
run_independent() {
    local task pid rc=0 log="$D/run-logs"
    local -a pids=() tasks=("$@")
    mkdir -p "$log"
    for task in "${tasks[@]}"; do
        if [[ "${INTERAL643_SERIAL_REPLAY:-0}" == 1 ]]; then
            "$task" || return "$?"
        else
            "$task" >"$log/$task.log" 2>&1 &
            pids+=("$!")
        fi
    done
    if [[ "${INTERAL643_SERIAL_REPLAY:-0}" != 1 ]]; then
        for pid in "${pids[@]}"; do
            wait "$pid" || rc=1
        done
        for task in "${tasks[@]}"; do cat "$log/$task.log"; done
    fi
    return "$rc"
}
recursive_routes() {
    python audit_transitive_documented_neighbors.py --work . --editions "$ED" --overlay-receipt ../interal642/six-edition-head-reopening-receipt.json --lewis "$L" --adjacency-cache "$A"
}
direct_routes() {
    python scan_all_documented_model_neighbors_indexed.py --work "$D" --base "$B" --overlay "$M" --editions "$ED" --adjacency-cache "$A"
}
ln -s "$ROOT/integrated-reviewed-bindings.jsonl.gz" "$D/"
run_independent recursive_routes direct_routes
for f in integrated-reviewed-bindings.jsonl.gz integrated-model-scope-evidence-receipt.json model-frequency-frontier-priorities.jsonl.gz transitive-documented-model-neighbors.jsonl.gz transitive-documented-model-neighbors-receipt.json; do
    ln -s "$ROOT/$f" "$U/"
done
python merge_documentary_frontier_universe.py --work "$U" --base "$B" --member "$M" --direct "$D"
python bound_reverse_documentary_neighbors.py --work "$U" --repo "$P" --spelling-cache "$C"
for s in .jsonl.gz -receipt.json; do
    cp "$U/all-documented-model-reverse-neighbors$s" "expanded-documentary-model-search$s"
    cp "$U/outside-model-neighbor-spelling-bounds$s" "expanded-outside-model-neighbor-spelling-bounds$s"
done
# Preserve scoped original-source protections when the candidate table hash changes.
french_book_caps() {
    python bind_original_french_book_spelling_caps.py --work . --repo "$P" --original "${INTERAL643_PINNED_LEXIQUE383:-Lexique383-original.tsv}"
}
italian_clitics() {
    python audit_italian_external_clitic_forms.py --work . --ed "$ED" --morph "${INTERAL643_PINNED_MORPH_IT:-it-morph/official.tgz}"
}
french_prefix_competitors() {
    python verify_french_independent_prefix_outside_competitors.py --work . --fr "$ED/fr.gz"
}
run_independent french_book_caps italian_clitics french_prefix_competitors
python assess_cross_source_model_frontier.py --work .
python compile_strict_rank_evidence_worklist.py --work .
python inventory_stage643_exact_remaining_work.py --work .
python audit_model_index_acceptance_status.py --work . --base "$B" --member "$M" --repo "$(dirname "$P")"
python verify_actual_frequency_intervals.py --work . --repo "$P"
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$P")"
# Prioritize batches whose exact scopes can share one source review. Hints never assign a model.
python compile_classical_donor_review_batches.py --work . --member "$M"
# A fixed signed native reading snapshot is optional for routine compute-only runs.
# When present, refresh exact source locators, not verified meaning or model decisions.
if [[ -n "${INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE:-}" ]]; then
    python attach_classical_batch_source_locators.py --work . --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE"
    python compile_stage643_earliest_blocker_triage.py --work . --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE" --member "$M"
    python plan_stage643_shared_formation_graph.py --work .
    python prioritize_stage643_complete_source_bundles.py --work .
    python scout_stage643_classical_terminal_links.py --work . --source "$L"
    python prioritize_verified_latin_pivot_reuse.py --work . --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE" --source "$L"
    python scout_lewis_short_first_header_bracketed_parents.py --work . --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE" --lewis "$L"
    python scout_latin_numbered_parent_locators.py --work . --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE" --source "$L"
fi
python audit_archival_partition_admissibility_queue.py --work .
if [[ -n "${INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE:-}" && -n "${INTERAL643_SIGNED_STAGE11_ARCHIVE:-}" ]]; then
    python prepare_development_registry_extension_rebinds.py --work . --source "$INTERAL643_SIGNED_STAGE11_ARCHIVE" --overlay "$M" --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE"
    python compile_registry_extension_donor_batches.py --work . --native "$INTERAL643_SIGNED_NATIVE_ARTICLE_CACHE"
fi
