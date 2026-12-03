#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python verify_fr_tlfi_priority_classical_chains.py --work . \
  --base ../interal641/snapshot/base.sqlite \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml
bash replay_checkpoint33.sh
