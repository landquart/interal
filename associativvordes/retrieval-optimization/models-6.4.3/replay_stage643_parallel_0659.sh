#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0629.sh "$out" "$base" \
 --reviewed-model-packet stage643-french-wave08-editorial-models.json \
 --reviewed-model-packet stage643-russian-editorial-reviewed-models-08.json \
 --reviewed-model-packet stage643-esit-wave08-editorial-models.json \
 --reviewed-model-packet stage643-russian-editorial-followup-models-08.json \
 --reviewed-model-packet stage643-ende-wave08-editorial-models.json \
 --reviewed-frequency-packet stage643-corpes-es-wave08.json --archived-frequency-packet stage643-archive-frequency-wave08.json "$@"
