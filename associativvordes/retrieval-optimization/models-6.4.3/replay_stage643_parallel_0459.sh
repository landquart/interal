#!/bin/bash
# Keep the stable predecessor replay opt-in packets explicit and additive.
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0429.sh "$out" "$base" \
 --reviewed-model-packet stage643-prompt4-es-it-wave3-models.json \
 --reviewed-model-packet stage643-russian-editorial-branches-reviewed-models-04.json \
 --reviewed-model-packet stage643-french-editorial-models-03.json \
 --reviewed-model-packet stage643-russian-editorial-followup-reviewed-models-04.json \
 --reviewed-model-packet stage643-english-wave04-editorial-models.json \
 --reviewed-frequency-packet stage643-corpes-single-head-floors-wave04.json \
 --reviewed-frequency-packet stage643-russian-transport-verb-pos-floor.json "$@"
