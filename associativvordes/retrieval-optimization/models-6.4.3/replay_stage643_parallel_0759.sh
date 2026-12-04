#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0729.sh "$out" "$base" \
 --reviewed-model-packet stage643-ende-wave10-editorial-models.json \
 --reviewed-model-packet stage643-esit-wave10-editorial-models.json \
 --reviewed-model-packet stage643-french-wave10-editorial-models.json \
 --reviewed-model-packet stage643-russian-editorial-reviewed-models-10.json \
 --reviewed-model-packet stage643-russian-editorial-followup-models-10.json \
 --reviewed-model-packet stage643-esit-wave10-followup-models.json \
 --reviewed-model-packet stage643-russian-editorial-priority-models-10.json \
 --reviewed-model-packet stage643-ende-wave10-followup-models.json \
 --reviewed-model-packet stage643-french-wave10-followup-models.json \
 --reviewed-frequency-packet stage643-corpes-es-wave10.json \
 --reviewed-frequency-packet stage643-russian-dual-pos-wave10.json \
 --reviewed-frequency-packet stage643-lexique-wave10.json "$@"
