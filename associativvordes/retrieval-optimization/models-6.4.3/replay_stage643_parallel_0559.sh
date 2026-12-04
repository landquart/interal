#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0529.sh "$out" "$base" \
 --reviewed-model-packet stage643-esit-wave06-editorial-models.json \
 --reviewed-model-packet stage643-russian-editorial-reviewed-models-06.json \
 --reviewed-model-packet stage643-french-wave06-editorial-models.json \
 --reviewed-frequency-packet stage643-corpes-es-verbs-wave06.json \
 --reviewed-frequency-packet stage643-animosity-web-floor.json \
 --reviewed-model-packet stage643-ende-wave06-editorial-models.json \
 --reviewed-model-packet stage643-french-wave06-companion-models.json \
 --reviewed-model-packet stage643-esit-wave06-followup-models.json \
 --reviewed-frequency-packet stage643-russian-komponent-pos-floor.json \
 --reviewed-frequency-packet stage643-interceder-lexique-floor.json \
 --reviewed-model-packet stage643-english-wave06-followup-models.json "$@"
