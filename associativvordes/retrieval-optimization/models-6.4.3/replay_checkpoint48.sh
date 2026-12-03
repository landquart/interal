#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
REPO=../interal641/repo/associativvordes
python verify_french_full_tlfi_classical_paths.py --work . --base "$BASE" --lewis "$LEWIS"
python bind_tlfi_full_French_original_lexeme_counts.py --work . --base "$BASE" --repo "$REPO" --native ../interal641/kaikki/fr.gz
# Rebuild the main proof graph first. The two diagnostic sidecars are then
# regenerated against the same exact model evidence and ranked graph.
STAGE643_USE_LATIN=1 bash replay_checkpoint44.sh
python inventory_stage643_exact_remaining_work.py --work .
python propose_shared_explicit_classical_candidates.py --work . --lewis "$LEWIS"
python -m unittest test_model_frequency_643.py
