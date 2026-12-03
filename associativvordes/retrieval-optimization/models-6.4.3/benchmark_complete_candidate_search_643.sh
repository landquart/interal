#!/usr/bin/env bash
# Compare the four-stage candidate graph with and without local warm caches.
cd "$(dirname "$0")"
set -eu -o pipefail
ROOT=$PWD
BASE=$ROOT/../interal641/snapshot/base.sqlite
MEMBER=$ROOT/../interal642/experimental-evidence.sqlite
REPO=$ROOT/../interal641/repo/associativvordes
ED=$ROOT/../interal641/kaikki
LEWIS=$ROOT/../review-inputs/stage641-native-sources/lewis-short.xml
FOL=$(mktemp -d "${TMPDIR:-/tmp}/interal643-timed-graph.XXXXXX")
echo "timing_output=$FOL"
for MODE in original cached; do
    mkdir -p "$FOL/$MODE/direct" "$FOL/$MODE/union"
    ln -sfn "$ROOT/../interal642" "$FOL/$MODE/interal642"
    W="$FOL/$MODE/union"
    D="$FOL/$MODE/direct"
    for f in integrated-reviewed-bindings.jsonl.gz integrated-model-scope-evidence-receipt.json model-frequency-frontier-priorities.jsonl.gz; do ln -sf "$ROOT/$f" "$W/"; done
    ln -sf "$ROOT/integrated-reviewed-bindings.jsonl.gz" "$D/"
    for k in english-gcide-attested-first-models english-gcide-supplementary-first-models spanish-dicca-attested-first-models italian-treccani-classical-and-local-exact-models italian-strig-exact-existing-model-scopes russian-vasmer-classical-formation-chains french-tlfi-full-classical-formation-paths french-original-parent-and-serial-models verified-shared-classical-model-paths; do ln -sf "$ROOT/$k.jsonl.gz" "$ROOT/$k-receipt.json" "$W/"; done
    a=(); b=()
    if [ "$MODE" = cached ]; then
      a=(--adjacency-cache "${INTERAL643_VERIFIED_ADJACENCY_CACHE:?warm dictionary cache required}")
      b=(--spelling-cache "${INTERAL643_PINNED_FREQUENCY_SPELLING_CACHE:?warm frequency cache required}")
    fi
    start=$(date +%s.%N)
    python audit_transitive_documented_neighbors.py --work "$W" --editions "$ED" --overlay-receipt ../interal642/six-edition-head-reopening-receipt.json --lewis "$LEWIS" "${a[@]}" >/dev/null
    python scan_all_documented_model_neighbors.py --work "$D" --base "$BASE" --overlay "$MEMBER" --editions "$ED" "${a[@]}" >/dev/null
    python merge_documentary_frontier_universe.py --work "$W" --base "$BASE" --member "$MEMBER" --direct "$D" >/dev/null
    python bound_reverse_documentary_neighbors.py --work "$W" --repo "$REPO" "${b[@]}" >/dev/null
    end=$(date +%s.%N)
    python -c 'from decimal import Decimal as D; import sys; print(D(sys.argv[2])-D(sys.argv[1]))' "$start" "$end" >"$FOL/$MODE/time"
    echo "$MODE $(cat "$FOL/$MODE/time")"
done
for f in transitive-documented-model-neighbors.jsonl.gz all-documented-model-reverse-neighbors.jsonl.gz outside-model-neighbor-spelling-bounds.jsonl.gz; do
  cmp "$FOL/original/union/$f" "$FOL/cached/union/$f"
  sha256sum "$FOL/cached/union/$f"
done
