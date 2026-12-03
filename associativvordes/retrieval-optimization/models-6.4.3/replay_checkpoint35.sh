#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python verify_pfeifer_section_attested_serial_models.py --work . --base ../interal641/snapshot/base.sqlite
bash replay_checkpoint34.sh
