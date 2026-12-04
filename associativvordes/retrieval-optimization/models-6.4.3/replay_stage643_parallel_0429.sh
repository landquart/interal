#!/bin/bash
set -eu
out=$1; base=$2; shift 2
python -B apply_stage643_directed_formation_delta.py --base "$base" \
 --eight-overlay eight-stream-8-reconciled-overlay.json --eight-frequency stage643-reconciled-russian-frequency.json \
 --eight-en-es-it stage643-reconciled-en-es-it-models.json --eight-en-it-frequency stage643-reconciled-en-it-floors.json \
 --reviewed-model-packet stage643-short-latin-reviewed-models.json --reviewed-model-packet stage643-short-latin-reviewed-models-02.json \
 --reviewed-model-packet stage643-short-latin-reviewed-models-03.json --reviewed-model-packet stage643-short-latin-reviewed-models-04.json \
 --reviewed-model-packet stage643-short-romance-reviewed-models-01.json \
 --reviewed-frequency-packet stage643-short-latin-corpes-floors.json --reviewed-frequency-packet stage643-admirador-pos-floor.json \
 --reviewed-frequency-packet stage643-short-latin-en-it-floors.json --reviewed-frequency-packet stage643-latin04-corpes-floors.json \
 --reviewed-frequency-packet stage643-altercation-floor.json --reviewed-frequency-packet stage643-sensoriel-lexique-floor.json \
 --reviewed-model-packet stage643-english-reviewed-models-01.json --reviewed-model-packet stage643-prompt4-es-it-models.json \
 --reviewed-model-packet stage643-french-editorial-models-01.json --reviewed-model-packet stage643-short-russian-reviewed-models-01.json \
 --reviewed-model-packet stage643-german-reviewed-models-01.json --reviewed-model-packet stage643-russian-companions-reviewed-models-02.json \
 --reviewed-frequency-packet stage643-parvenu-bnc-floor.json --reviewed-frequency-packet stage643-context-guarded-bnc-floors.json \
 --reviewed-model-packet stage643-english-reviewed-models-02.json --reviewed-model-packet stage643-german-reviewed-models-02.json \
 --reviewed-model-packet stage643-french-editorial-models-02.json --reviewed-model-packet stage643-prompt4-es-it-wave2-models.json \
 --reviewed-model-packet stage643-russian-editorial-branches-reviewed-models-03.json \
 --reviewed-frequency-packet stage643-fresh-russian-noun-pos-floors.json --reviewed-frequency-packet stage643-lumineszenz-dlex-floor.json \
 --reviewed-frequency-packet stage643-solitaer-exact-case-dlex-floor.json \
 --out "$out" "$@"
