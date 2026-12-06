#!/usr/bin/env bash
# Apply one independently checked French lexical-source packet and rerank its checkpoint.
set -euo pipefail
if [ "$#" != 10 ]; then
  echo "usage: $0 PRIOR OWNER FREQ BOOKS WIKI MODE PACKET PACKET_SHA EXPECTED_INDEX_SHA OUT" >&2
  exit 2
fi
root="$(cd "$(dirname "$0")" && pwd)"
pack="$root/closeout-replay-20261206"
export PYTHONPATH="$root:$pack${PYTHONPATH:+:$PYTHONPATH}"
base="$1"; owner="$2"; freq="$3"; books="$4"; wiki="$5"; mode="$6"; packet="$7"; delta="$8"; expected="$9"; final="${10}"
source "$root/replay_stage643_rank_role_inputs.sh"
test ! -e "$final"
actual="$(sha256sum -- "$base/index.sqlite")"
test "${actual%% *}" = "$expected"
mkdir -p "$(dirname "$final")"
stamp="$(mktemp -d "$(dirname "$final")/.stage643-fr-frequency.XXXXXXXX")"
trap 'rm -rf -- "$stamp"' EXIT
case "$mode" in
  full)
    python -c 'from pathlib import Path; import sys; from verify_stage643_exact_frequency_increment import locked_originals; locked_originals(*map(Path,sys.argv[1:]))' "$books" "$wiki" "$packet"
    python "$pack/stage643_fr_lexical_ipm.py" apply --index "$base/index.sqlite" --delta "$packet" --delta-sha "$delta" --out "$stamp/index.sqlite"
    ;;
  subtotal)
    python "$pack/apply_verified_fr_pos_subtotals.py" --index "$base/index.sqlite" --books "$books" --wiki "$wiki" --packet "$packet" --delta-sha "$delta" --out "$stamp/index.sqlite"
    ;;
  combined)
    current="$(sha256sum -- "$packet")"
    test "${current%% *}" = "$delta"
    python -c 'from pathlib import Path; import sys; from verify_stage643_exact_frequency_increment import split_full_and_subtotal; split_full_and_subtotal(*map(Path,sys.argv[1:]))' "$packet" "$stamp"
    full="$stamp/full.jsonl.gz"; subtotal="$stamp/subtotal.jsonl.gz"
    hf="$(sha256sum -- "$full")"; hs="$(sha256sum -- "$subtotal")"
    python -c 'from pathlib import Path; import sys; from verify_stage643_exact_frequency_increment import locked_originals; locked_originals(*map(Path,sys.argv[1:]))' "$books" "$wiki" "$full"
    python "$pack/stage643_fr_lexical_ipm.py" apply --index "$base/index.sqlite" --delta "$full" --delta-sha "${hf%% *}" --out "$stamp/full.sqlite"
    python "$pack/apply_verified_fr_pos_subtotals.py" --index "$stamp/full.sqlite" --books "$books" --wiki "$wiki" --packet "$subtotal" --delta-sha "${hs%% *}" --out "$stamp/index.sqlite"
    python -c 'from pathlib import Path; import sys; from verify_stage643_exact_frequency_increment import join_receipts; join_receipts(*map(Path,sys.argv[1:]))' "$stamp/full.json" "$stamp/index.json" "$packet" "$stamp/combined.json"
    mv -- "$stamp/combined.json" "$stamp/index.json"
    rm -- "$stamp/full.sqlite" "$stamp/full.json" "$full" "$subtotal"
    ;;
  *)
    exit 2
    ;;
esac
mv -- "$stamp/index.json" "$stamp/receipt.json"
cp -- "$base/remaining.jsonl.gz" "$stamp/remaining.jsonl.gz"
cat "$pack"/newmodel-documentary-frontier-overlay.jsonl.gz.part-* > "$stamp/documentary-outside.jsonl.gz"
cat "$pack"/four-lane-documentary-overlay.jsonl.gz.part-* > "$stamp/extended-outside.jsonl.gz"
cat "$pack"/extended-corpus-ceilings.jsonl.gz.part-* > "$stamp/extended-ceilings.jsonl.gz"
python "$pack/rank_closeout_frequency.py" --index "$stamp/index.sqlite" --queue "$stamp/remaining.jsonl.gz" --frequency "$freq" \
 --outside "$root/cross-source-model-frontier-ranking.jsonl.gz" --documentary-outside "$stamp/documentary-outside.jsonl.gz" --documentary-ceilings "$pack/documentary-exact-spelling-ceilings.jsonl.gz" --extended-outside "$stamp/extended-outside.jsonl.gz" --extended-ceilings "$stamp/extended-ceilings.jsonl.gz" --inherited-role-gate "$role_gate" --heritage-delta "$root/owner-model-review.jsonl.gz" \
 --protected-aliases "$pack/protected-aliases-1.json" --ordinary-aliases "$pack/exact-owner-archive-aliases.jsonl.gz" --model-aliases "$pack/reviewed-latin-model-aliases-1.json" "${outside_rank_args[@]}" --out "$stamp/rank"
python "$pack/plan_remaining_closeout.py" --index "$stamp/index.sqlite" --owner "$owner" --queue "$stamp/remaining.jsonl.gz" --rank "$stamp/rank" --base-role "$pack/es-criar-base-role.jsonl.gz" --base-role "$pack/es-anima-base-role.jsonl.gz" --base-role "$pack/es-fierro-base-role.jsonl.gz" --base-role "$pack/es-fundo-base-role.jsonl.gz" --base-role "$pack/es-critical-base-role.jsonl.gz" --base-role "$pack/fr-tisser-base-role.jsonl.gz" --base-role "$pack/es-owner-don-and-plural-base-role.jsonl.gz" --base-role "$pack/es-rene-clitic-participle-base-role.jsonl.gz" --base-role "$pack/es-simil-unmarked-base-role.jsonl.gz" --base-role "$pack/es-four-final-base-role.jsonl.gz" --base-role "$pack/es-diciente-base-role.jsonl.gz" "${role_plan_args[@]}" --out "$stamp/plan"
rm -- "$stamp/documentary-outside.jsonl.gz" "$stamp/extended-outside.jsonl.gz" "$stamp/extended-ceilings.jsonl.gz"
mv -T -- "$stamp" "$final"
trap - EXIT
