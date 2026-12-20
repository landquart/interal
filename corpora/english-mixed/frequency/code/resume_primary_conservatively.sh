#!/usr/bin/env bash
# Resume original fingerprint without rewriting any completed primary annotation checkpoint.
set -euo pipefail
P="$1";B="$2";Q="$P/annotations/primary-cached"
export PYTHONPATH="$B/toolkit/vendor:$P/state/code" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
exec 8>"$P/state/primary-resumption.lock"
if ! flock -n 8; then echo 'The primary resumption already runs'; exit 0; fi
for N in 3 2 1; do
 LOG="$P/state/primary-stage4-resume-$N.log"
 printf 'Waiting for safe memory and then restoring %s workers; existing valid annotation frames are reused.\n' "$N"
 while awk -v n="$N" '/^MemAvailable:/{exit ($2>=1200000+n*850000)?1:0}' /proc/meminfo; do sleep 8; done
 if python "$P/state/code/annotate_stage4.py" --in "$P/state/primary-shards" --out "$Q" --models "$B/toolkit/models" --model-lock "$P/evidence/models-lock.json" --engine stanza-fast --workers "$N" >> "$LOG" 2>&1; then
   printf 'All primary manifests authenticated and required shard processing completed.\n'; exit 0
 fi
 if ! tail -60 "$LOG" | grep -q 'BrokenProcessPool'; then printf 'Preserving non-transient failure at worker level %s\n' "$N"; exit 2; fi
 printf 'Worker interrupted; preserved SHA-validated outputs and retrying with lower process count.\n'
 sleep 6
done
printf 'All bounded smaller retries exhausted; prior valid outputs retained.\n'
exit 3

