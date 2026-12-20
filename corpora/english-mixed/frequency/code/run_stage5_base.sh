#!/usr/bin/env bash
# First complete dictionary/patch pass can run while Stage4 is still filling verified shards.
set -euo pipefail
export PYTHONPATH="${PWD}/toolkit/vendor:${PWD}/code:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
n="$(python -c 'import json;print(len(json.load(open("stage2/final/clean-manifest.json"))["blocks"]))')"
python code/audit_stage5.py --annotations stage4/fast --patches stage5/base --counts stage6/base-counts --lexicon agent-lexicon/output/english-evidence.sqlite --extra-heads agent-lexicon/batch-pilot-final.tsv --rules s_been --watch --required-blocks "$n" --workers "${1:-2}"
