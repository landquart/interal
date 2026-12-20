#!/usr/bin/env bash
# Package the experimental deliverable once both complete builds and the separate reviews exist.
set -euo pipefail
P="$1";B="$2";E="$P/evidence";K="$P/state/code";F="$B/final-frequency"
export PYTHONPATH="$B/toolkit/vendor:$K" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$F/experiment-package"
exec 9>"$F/experiment-package/packing.lock"
if ! flock -n 9; then echo 'The final packager already runs'; exit 0; fi
need=("$F/stage6/stage6-receipt.json" "$F/stage7/mechanical-and-blind.json" "$F/stage7/rebuild-provenance.json" "$F/stage7/genre-sensitivity.json" "$F/stage7/production-coverage.json" "$F/stage7/development-coverage.json"
      "$E/stage7-frequency-strata-review.json" "$E/stage2-recovery-verification.json" "$E/stage7-blind-recovery-receipt.json" "$E/kaikki-real-corpus-ab.json")
for file in "${need[@]}"; do while [ ! -s "$file" ]; do sleep 8; done; done
EXP=()
if [ -s "$E/stage3-engine-comparison.json" ];then EXP+=(--experiments "$E/stage3-engine-comparison.json")
elif [ -s "$E/charlm-in-domain-dev.json" ];then EXP+=(--experiments "$E/charlm-in-domain-dev.json"); fi
python "$K/export_stage8.py" --stage2 "$P/state/final-shards" --stage3 "$B/stage3" --stage5 "$F/stage5" --stage6 "$F/stage6" --stage7 "$F/stage7" --out "$F/experiment-package" \
 --index-production-summary "$F/stage7/production-coverage.json" --index-development-summary "$F/stage7/development-coverage.json" \
 --genre-sensitivity "$F/stage7/genre-sensitivity.json" --second-build "$F/stage7/rebuild-provenance.json" --frequency-review "$E/stage7-frequency-strata-review.json" \
 --source-recovery "$E/stage2-recovery-verification.json" --evidence-audit "$E/kaikki-effective-evidence.json" --evidence-regression "$E/kaikki-real-corpus-ab.json" \
 --rereview-agreement "$E/stage7-blind-recovery-receipt.json" "${EXP[@]}"
(cd "$F/experiment-package"; sha256sum -c SHA256SUMS)

