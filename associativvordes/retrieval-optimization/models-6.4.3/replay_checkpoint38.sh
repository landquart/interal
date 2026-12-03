#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python replay_russian_subtitle_source_pipeline.py --work . --raw opensubtitles/2018-ru.txt \
  --approved '../interal641/repo/associativvordes/frequency lists/ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json' \
  --snapshot "${RU_SUBTITLE_REPLAY_CACHE:-/tmp/interal643-ru-pymorphy-replay-micros}" --workers 5
python bind_russian_subtitle_verified_noun_floors.py --work . --repo ../interal641/repo/associativvordes
python screen_russian_two_outside_frontiers.py --work . --base ../interal641/snapshot/base.sqlite \
  --repo ../interal641/repo/associativvordes --ru ../interal641/kaikki/ru.gz --baseline
python triage_russian_outside_surface_forms.py --work . --baseline
bash replay_checkpoint37.sh
