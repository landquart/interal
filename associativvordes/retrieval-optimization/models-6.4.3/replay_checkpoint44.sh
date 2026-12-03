#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$PWD"
BASE=../interal641/snapshot/base.sqlite
MEMBER=../interal642/experimental-evidence.sqlite
REPO=../interal641/repo/associativvordes
BXML=raw-bnc/BNC-XML-2554.zip
BLEDGER=raw-bnc/bnc-doc.num.xz
ED=../interal641/kaikki
python replay_bnc_document_control_links.py --work . --edition "$BXML" --legacy "$BLEDGER"
python replay_bnc_identical_document_bags.py --work . --edition "$BXML" --legacy "$BLEDGER"
python replay_bnc_legacy_markup_bags.py --work . --edition "$BXML" --legacy "$BLEDGER"
python bind_bnc_exact_document_frequency_floors.py --work . --base "$BASE" --repo "$REPO"
bash replay_checkpoint29.sh
lewis_args=()
if [[ "${STAGE643_USE_LATIN:-0}" == 1 ]]; then
    lewis_args=(--lewis ../review-inputs/stage641-native-sources/lewis-short.xml)
fi
python audit_transitive_documented_neighbors.py --work . --editions "$ED" --overlay-receipt ../interal642/six-edition-head-reopening-receipt.json "${lewis_args[@]}"
direct=$(mktemp -d "$ROOT/../.reverse44.XXXXXX")
union=$(mktemp -d "$ROOT/../.union44.XXXXXX")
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
python assess_cross_source_model_frontier.py --work .
python audit_model_index_acceptance_status.py --work . --base "$BASE" --member "$MEMBER" --repo "$(dirname "$REPO")"
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
python -m unittest test_model_frequency_643.py
