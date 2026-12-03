#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$PWD"
BASE=../interal641/snapshot/base.sqlite
MEMBER=../interal642/experimental-evidence.sqlite
REPO=../interal641/repo/associativvordes
ED=../interal641/kaikki
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
python verify_french_original_parent_and_serial_models.py --work . --cache "${INTERAL643_TLFI_CACHE:-/tmp/interal-cnrtl}" --lewis "$LEWIS"
python bind_tlfi_full_French_original_lexeme_counts.py --work . --base "$BASE" --repo "$REPO" --native "$ED/fr.gz" --serial
python verify_english_gcide_first_models.py --work . --base "$BASE" --member "$MEMBER" --lewis "$LEWIS" --supplement
python audit_english_gcide_exact_historical_roles.py --work . --source gcide-0.54.tar.xz
python bind_additional_BNC_named_lexical_document_floors.py --work . --base "$BASE" --repo "$REPO" --raw raw-bnc/bnc-clean2.tsv --xml raw-bnc/BNC-XML-2554.zip --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --native "$ED/en.gz" --supplement
bash replay_checkpoint29.sh
python audit_transitive_documented_neighbors.py --work . --editions "$ED" --overlay-receipt ../interal642/six-edition-head-reopening-receipt.json --lewis "$LEWIS"
direct=$(mktemp -d "$ROOT/../.reverse53.XXXXXX")
union=$(mktemp -d "$ROOT/../.union53.XXXXXX")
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
python inventory_stage643_exact_remaining_work.py --work .
python compare_owner_registry_snapshot_to_verified_models.py --work . --base "$BASE" --owner '../review-inputs/Interal_180_etap02_final подправлено.docx'
python -m unittest test_model_frequency_643.py
