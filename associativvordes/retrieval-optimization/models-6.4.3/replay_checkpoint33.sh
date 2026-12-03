#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python reconcile_documented_model_keys.py --work . --base ../interal641/snapshot/base.sqlite
bash replay_checkpoint32.sh
