#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python verify_german_historical_prefix_lanes.py --work . \
  --base ../interal641/snapshot/base.sqlite --member ../interal642/experimental-evidence.sqlite \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml
python verify_spanish_nutritivo_documentary_lane.py --work .
bash replay_checkpoint29.sh
python -m unittest test_model_frequency_643.py
