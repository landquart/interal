#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0759.sh "$out" "$base" --reviewed-model-packet post_wave10_editorial_models.json "$@"
