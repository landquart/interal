#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python verify_german_pfeifer_priority_prefixes.py --work . \
  --base ../interal641/snapshot/base.sqlite \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml \
  --headfile pfeifer-etymwb-headwords-1.0.257.json
bash replay_checkpoint30.sh
