#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
bash replay_stage643_parallel_0659.sh "$out" "$base" --reviewed-frequency-packet stage643-russian-dual-pos-wave08.json "$@"
