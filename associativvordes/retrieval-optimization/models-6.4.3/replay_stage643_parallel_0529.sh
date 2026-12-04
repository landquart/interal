#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0459.sh "$out" "$base" \
 --reviewed-model-packet stage643-german-wave05-editorial-models.json \
 --reviewed-model-packet stage643-french-editorial-models-04.json \
 --reviewed-model-packet stage643-russian-editorial-reviewed-models-05.json \
 --reviewed-frequency-packet stage643-corpes-pretexto-floor.json \
 --reviewed-frequency-packet stage643-interculturel-lexique-floor.json \
 --reviewed-model-packet stage643-english-wave05-editorial-models.json \
 --reviewed-model-packet stage643-french-editorial-frontier-models.json \
 --reviewed-model-packet stage643-prompt4-es-it-wave4-models.json \
 --reviewed-frequency-packet stage643-russian-deportatsiya-pos-floor.json \
 --reviewed-model-packet stage643-russian-editorial-followup-reviewed-models-05.json "$@"
