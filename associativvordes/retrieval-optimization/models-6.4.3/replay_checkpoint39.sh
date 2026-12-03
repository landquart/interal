#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python verify_italian_treccani_early_formations.py --work . --base ../interal641/snapshot/base.sqlite \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml
python bind_italian_treccani_corpus_lanes.py --work . --base ../interal641/snapshot/base.sqlite \
  --repo ../interal641/repo/associativvordes --morph it-morph/official.tgz --mod ../interal641/kaikki/it.gz \
  --native ../review-inputs/stage641-native-sources/it-native.gz
bash replay_checkpoint38.sh
