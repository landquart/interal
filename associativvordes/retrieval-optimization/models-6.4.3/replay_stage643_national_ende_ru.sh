#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_historical_reuse.sh "$out" "$base" \
 --reviewed-model-packet stage643-shared-history-priority-models.json \
 --reviewed-model-packet stage643-shared-history-thll-models.json \
 --reviewed-model-packet stage643-shared-history-gratuitus-dependent-models.json \
 --reviewed-model-packet stage643-shared-history-gratitudo-models.json \
 --reviewed-frequency-packet stage643-shared-history-gratuitus-web-floors.json \
 --reviewed-frequency-packet stage643-shared-history-gratuitus-lexique-floor.json \
 --reviewed-frequency-packet stage643-shared-history-gratuitus-corpes-floor.json \
 --reviewed-frequency-packet stage643-shared-history-gratitudo-web-floor.json \
 --reviewed-frequency-packet stage643-shared-history-gratitudo-corpes-floor.json \
 --reviewed-model-packet stage643-national-ende-ru-en-models.json \
 --reviewed-model-packet stage643-national-ende-ru-de-models.json \
 --reviewed-model-packet stage643-national-ende-ru-ru-models.json \
 --reviewed-model-packet stage643-national-ende-ru-exact-pivot-models.json "$@"
