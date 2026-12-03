#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
V='vasmer-master(1).zip'
MEMBER=../interal642/experimental-evidence.sqlite
BASE=../interal641/snapshot/base.sqlite
python audit_russian_vasmer_native_model_routes.py --work . --source "$V" --member "$MEMBER" --filtered ../interal642/catalogue64/vasmer.sqlite
python verify_russian_vasmer_classical_model_chains.py --work . --base "$BASE" --source "$V" --lewis ../review-inputs/stage641-native-sources/lewis-short.xml
python bind_russian_vasmer_frequency_lanes.py --work . --base "$BASE" --repo ../interal641/repo/associativvordes
bash replay_checkpoint35.sh
