#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python extract_fr_tlfi_direct_formation_cues.py --work . --cache /tmp/interal-cnrtl \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml --tag expanded
python verify_fr_tlfi_expanded_early_models.py --work . --base ../interal641/snapshot/base.sqlite \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml
python bind_italian_subtitle_plural_noun_lane.py --work . --base ../interal641/snapshot/base.sqlite \
  --repo ../interal641/repo/associativvordes --morph it-morph/official.tgz \
  --package es-wordlist-original/hermit_frequency_json_ipm6_package.zip \
  --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --src opensubtitles
bash replay_checkpoint39.sh
