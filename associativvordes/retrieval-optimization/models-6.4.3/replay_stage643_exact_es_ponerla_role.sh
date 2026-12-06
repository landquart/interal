#!/usr/bin/env bash
# Validate the exact PON idiom clitic variant for rank only and preserve both verified outside aliases.
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo "usage: $0 BASELINE_REPLAY OWNER_INDEX FREQUENCY_SQLITE NEW_OUT" >&2
  exit 2
fi
root="$(cd "$(dirname "$0")" && pwd)"
pack="$root/closeout-replay-20261206"
export PYTHONPATH="$root:$pack${PYTHONPATH:+:$PYTHONPATH}"
base="$1"; owner="$2"; freq="$3"; final="$4"
test ! -e "$final"
mkdir -p "$(dirname "$final")"
stamp="$(mktemp -d "$(dirname "$final")/.stage643-role-rank.XXXXXXXX")"
trap 'rm -rf -- "$stamp"' EXIT
test "$(sha256sum "$base/index.sqlite" | cut -d' ' -f1)" = 094c4de1fc8051760528951dbd95028ab560e8db03f0766d886be341003b0416
python - "$base" <<'PIN'
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]); a=json.loads((p/'rank/receipt.json').read_text())['inputs']
assert a['inherited_role_gate']=='2d36cd85fed179dcdb00a7be200ff4697fbabb7c7e4b665d9d0819afb39da5ca'
assert a['queue']==hashlib.sha256((p/'remaining.jsonl.gz').read_bytes()).hexdigest()
assert a['late_outside_source_ceiling']=='bc0a6422b5300a87ccc08f361c39fabee4b07cbd2afb3d84559c9a8fe4caf218'
PIN
ln -- "$base/index.sqlite" "$stamp/index.sqlite"
ln -- "$base/remaining.jsonl.gz" "$stamp/remaining.jsonl.gz"
ln -- "$base/receipt.json" "$stamp/receipt.json"
cat "$pack"/newmodel-documentary-frontier-overlay.jsonl.gz.part-* > "$stamp/documentary-outside.jsonl.gz"
cat "$pack"/four-lane-documentary-overlay.jsonl.gz.part-* > "$stamp/extended-outside.jsonl.gz"
cat "$pack"/extended-corpus-ceilings.jsonl.gz.part-* > "$stamp/extended-ceilings.jsonl.gz"
python "$pack/rank_closeout_frequency.py" --index "$stamp/index.sqlite" --queue "$stamp/remaining.jsonl.gz" --frequency "$freq" \
 --outside "$root/cross-source-model-frontier-ranking.jsonl.gz" --documentary-outside "$stamp/documentary-outside.jsonl.gz" --documentary-ceilings "$pack/documentary-exact-spelling-ceilings.jsonl.gz" --extended-outside "$stamp/extended-outside.jsonl.gz" --extended-ceilings "$stamp/extended-ceilings.jsonl.gz" --inherited-role-gate "$pack/exact-inherited-role-methodology-review-v6.json.gz" --heritage-delta "$root/owner-model-review.jsonl.gz" \
 --protected-aliases "$pack/protected-aliases-1.json" --ordinary-aliases "$pack/exact-owner-archive-aliases.jsonl.gz" --model-aliases "$pack/reviewed-latin-model-aliases-1.json" --outside-grammatical-alias "$pack/fr-two-outside-noun-canonical-aliases.jsonl.gz" --late-outside-source-ceiling "$pack/fr-puritaine-exact-approved-book-upper.jsonl.gz" --out "$stamp/rank"
python "$pack/plan_remaining_closeout.py" --index "$stamp/index.sqlite" --owner "$owner" --queue "$stamp/remaining.jsonl.gz" --rank "$stamp/rank" --base-role "$pack/es-criar-base-role.jsonl.gz" --base-role "$pack/es-anima-base-role.jsonl.gz" --base-role "$pack/es-fierro-base-role.jsonl.gz" --base-role "$pack/es-fundo-base-role.jsonl.gz" --base-role "$pack/es-critical-base-role.jsonl.gz" --base-role "$pack/fr-tisser-base-role.jsonl.gz" --base-role "$pack/es-owner-don-and-plural-base-role.jsonl.gz" --base-role "$pack/es-rene-clitic-participle-base-role.jsonl.gz" --base-role "$pack/es-simil-unmarked-base-role.jsonl.gz" --base-role "$pack/es-four-final-base-role.jsonl.gz" --base-role "$pack/es-diciente-base-role.jsonl.gz" --base-role "$pack/it-donare-exact-base-role.jsonl.gz" --rank-role-gate "$pack/exact-inherited-role-methodology-review-v6.json.gz" --out "$stamp/plan"
rm -- "$stamp/documentary-outside.jsonl.gz" "$stamp/extended-outside.jsonl.gz" "$stamp/extended-ceilings.jsonl.gz"
mv -T -- "$stamp" "$final"
trap - EXIT
