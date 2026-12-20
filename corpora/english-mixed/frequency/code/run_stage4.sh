#!/usr/bin/env bash
# Execute from the English frequency workspace. Annotation shards reconstruct the licensed corpus; keep them private.
set -euo pipefail
export PYTHONPATH="${PWD}/toolkit/vendor:${PWD}/code:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python code/annotate_stage4.py --in stage2/final --out stage4/fast --models toolkit/models --model-lock stage3/models-lock.json --engine stanza-fast --workers "${1:-6}"
