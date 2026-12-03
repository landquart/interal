#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python extract_fr_tlfi_direct_formation_cues.py --work . --cache /tmp/interal-cnrtl \
  --lewis ../review-inputs/stage641-native-sources/lewis-short.xml --tag full
python verify_fr_tlfi_declared_base_suffixes.py --work .
python bind_italian_open_subtitle_context_lanes.py --work . --base ../interal641/snapshot/base.sqlite \
  --repo ../interal641/repo/associativvordes --pkg es-wordlist-original/hermit_frequency_json_ipm6_package.zip \
  --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --src opensubtitles
bash replay_checkpoint40.sh
