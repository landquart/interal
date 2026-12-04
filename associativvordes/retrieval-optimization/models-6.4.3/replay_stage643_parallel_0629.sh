#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0559.sh "$out" "$base" \
 --reviewed-model-packet stage643-esit-wave07-editorial-models.json \
 --reviewed-model-packet stage643-russian-editorial-reviewed-models-07.json \
 --reviewed-model-packet stage643-russian-editorial-followup-models-07.json \
 --reviewed-model-packet stage643-english-wave07-editorial-models.json \
 --reviewed-frequency-packet stage643-corpes-es-wave07.json \
 --reviewed-frequency-packet stage643-intercontinentale-web-floor.json \
 --reviewed-model-packet stage643-french-wave07-editorial-models.json \
 --reviewed-model-packet stage643-ende-wave07-followup-models.json \
 --reviewed-frequency-packet stage643-russian-dual-pos-wave07.json \
 --reviewed-model-packet stage643-ende-wave07-technical-models.json \
 --reviewed-model-packet stage643-esit-wave07-followup-models.json \
 --reviewed-frequency-packet stage643-lexique-wave07.json "$@"
