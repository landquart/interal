#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEM=../interal642/experimental-evidence.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
GIT=../interal641/repo
REPO="$GIT/associativvordes"
ED=../interal641/kaikki
python verify_reconciled_shared_classical_pivots.py --work . --base "$BASE" --member "$MEM" --lewis "$LEWIS" --cache /tmp/interal-treccani
python bind_tlfi_full_French_original_lexeme_counts.py --shared --work . --base "$BASE" --repo "$REPO" --native "$ED/fr.gz"
python bind_pfeifer_serial_scoped_dlex_frequencies.py --shared --work . --base "$BASE" --repo "$REPO" --native "$ED/de.gz"
python bind_italian_treccani_corpus_lanes.py --shared --work . --base "$BASE" --repo "$REPO"   --morph it-morph/official.tgz --mod "$ED/it.gz" --native ../review-inputs/stage641-native-sources/it-native.gz
python verify_two_stage_F_P_and_affix_controls.py --work . --repo "$REPO"
python audit_tlfi_direct_versus_comparative_routes.py --work . --cache /tmp/interal-cnrtl
STAGE643_USE_LATIN=1 bash replay_checkpoint44.sh
python inventory_stage643_exact_remaining_work.py --work .
python propose_shared_explicit_classical_candidates.py --work . --lewis "$LEWIS" --enforce-tlfi-role
python -m unittest test_model_frequency_643.py
