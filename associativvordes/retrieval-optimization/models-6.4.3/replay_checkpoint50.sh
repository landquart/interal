#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEM=../interal642/experimental-evidence.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
REPO=../interal641/repo/associativvordes
python verify_spanish_dicca_first_models.py --work . --base "$BASE" --member "$MEM" --lewis "$LEWIS"
python bind_dicca_corpus_lexeme_frequency.py --work . --base "$BASE" --repo "$REPO" --native ../interal641/kaikki/es.gz
STAGE643_USE_LATIN=1 bash replay_checkpoint44.sh
python inventory_stage643_exact_remaining_work.py --work .
python compare_owner_registry_snapshot_to_verified_models.py --work . --base "$BASE" --owner '../review-inputs/Interal_180_etap02_final подправлено.docx'
python distinguish_archival_receipts_from_working_admissibility.py --work . --base "$BASE" --member "$MEM"
python -m unittest test_model_frequency_643.py
