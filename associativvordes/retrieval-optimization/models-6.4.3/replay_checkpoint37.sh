#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python screen_russian_two_outside_frontiers.py --work . --base ../interal641/snapshot/base.sqlite \
  --repo ../interal641/repo/associativvordes --ru ../interal641/kaikki/ru.gz
bash replay_checkpoint36.sh
