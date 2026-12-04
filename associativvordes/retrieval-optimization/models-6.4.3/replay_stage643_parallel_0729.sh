#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0659b.sh "$out" "$base" \
 --reviewed-model-packet stage643-ende-wave09-editorial-models.json \
 --reviewed-model-packet stage643-esit-wave09-editorial-models.json \
 --reviewed-model-packet stage643-french-wave09-editorial-models.json \
 --reviewed-model-packet stage643-russian-editorial-reviewed-models-09.json \
 --reviewed-model-packet stage643-russian-editorial-followup-models-09.json \
 --reviewed-model-packet stage643-ende-wave09-followup-models.json \
 --reviewed-model-packet stage643-esit-wave09-followup-models.json \
 --reviewed-model-packet stage643-french-wave09-followup-models.json \
 --reviewed-frequency-packet stage643-corpes-es-wave09.json \
 --reviewed-frequency-packet stage643-dlex-unique-adjectives-wave09.json \
 --reviewed-frequency-packet stage643-russian-dual-pos-wave09.json \
 --reviewed-frequency-packet stage643-lexique-wave09.json \
 --reviewed-frequency-packet stage643-corpes-es-wave09b.json "$@"
