#!/usr/bin/env bash
# Validate and apply one exact outsider alias only to rank; catalogue bytes stay unchanged.
set -euo pipefail
if { [ "$#" -ne 5 ] && [ "$#" -ne 6 ]; }; then
  echo "usage: $0 BASELINE_REPLAY OWNER_INDEX FREQUENCY_SQLITE ORIGINAL_FR_DICTIONARY NEW_OUT [REVIEWED_ALIAS_PACKET]" >&2
  exit 2
fi
root="$(cd "$(dirname "$0")" && pwd)"
pack="$root/closeout-replay-20261206"
export PYTHONPATH="$root:$pack${PYTHONPATH:+:$PYTHONPATH}"
base="$1"; owner="$2"; freq="$3"; raw="$4"; final="$5"
test ! -e "$final"
mkdir -p "$(dirname "$final")"
stamp="$(mktemp -d "$(dirname "$final")/.stage643-alias-rank.XXXXXXXX")"
trap 'rm -rf -- "$stamp"' EXIT
test "$(sha256sum "$base/index.sqlite" | cut -d' ' -f1)" = a8ad9f9a6ad32dbb66557187ae67063b5690fcd86f07d40fc00535efdb2c9750
test "$(sha256sum "$base/remaining.jsonl.gz"|cut -d' ' -f1)" = c332adbd90c8b2f23b04a309ee1cae3932b380512fe7180dbced7785871a7ea6
alias_packet="${6:-$pack/fr-habitante-3948-canonical-alias-review.jsonl.gz}"
python "$pack/stage643_exact_outside_grammatical_alias.py" "$raw" "$alias_packet"
ln -- "$base/index.sqlite" "$stamp/index.sqlite"
ln -- "$base/remaining.jsonl.gz" "$stamp/remaining.jsonl.gz"
ln -- "$base/receipt.json" "$stamp/receipt.json"
cat "$pack"/newmodel-documentary-frontier-overlay.jsonl.gz.part-* > "$stamp/documentary-outside.jsonl.gz"
cat "$pack"/four-lane-documentary-overlay.jsonl.gz.part-* > "$stamp/extended-outside.jsonl.gz"
cat "$pack"/extended-corpus-ceilings.jsonl.gz.part-* > "$stamp/extended-ceilings.jsonl.gz"
python "$pack/rank_closeout_frequency.py" --index "$stamp/index.sqlite" --queue "$stamp/remaining.jsonl.gz" --frequency "$freq" \
 --outside "$root/cross-source-model-frontier-ranking.jsonl.gz" --documentary-outside "$stamp/documentary-outside.jsonl.gz" --documentary-ceilings "$pack/documentary-exact-spelling-ceilings.jsonl.gz" --extended-outside "$stamp/extended-outside.jsonl.gz" --extended-ceilings "$stamp/extended-ceilings.jsonl.gz" --inherited-role-gate "$pack/exact-inherited-role-methodology-review-v4.json.gz" --heritage-delta "$root/owner-model-review.jsonl.gz" \
 --protected-aliases "$pack/protected-aliases-1.json" --ordinary-aliases "$pack/exact-owner-archive-aliases.jsonl.gz" --model-aliases "$pack/reviewed-latin-model-aliases-1.json" --outside-grammatical-alias "$alias_packet" --out "$stamp/rank"
python "$pack/plan_remaining_closeout.py" --index "$stamp/index.sqlite" --owner "$owner" --queue "$stamp/remaining.jsonl.gz" --rank "$stamp/rank" --base-role "$pack/es-criar-base-role.jsonl.gz" --base-role "$pack/es-anima-base-role.jsonl.gz" --base-role "$pack/es-fierro-base-role.jsonl.gz" --base-role "$pack/es-fundo-base-role.jsonl.gz" --base-role "$pack/es-critical-base-role.jsonl.gz" --base-role "$pack/fr-tisser-base-role.jsonl.gz" --base-role "$pack/es-owner-don-and-plural-base-role.jsonl.gz" --base-role "$pack/es-rene-clitic-participle-base-role.jsonl.gz" --base-role "$pack/es-simil-unmarked-base-role.jsonl.gz" --base-role "$pack/es-four-final-base-role.jsonl.gz" --base-role "$pack/es-diciente-base-role.jsonl.gz" --base-role "$pack/it-donare-exact-base-role.jsonl.gz" --rank-role-gate "$pack/exact-inherited-role-methodology-review-v4.json.gz" --out "$stamp/plan"
rm -- "$stamp/documentary-outside.jsonl.gz" "$stamp/extended-outside.jsonl.gz" "$stamp/extended-ceilings.jsonl.gz"
mv -T -- "$stamp" "$final"
trap - EXIT
