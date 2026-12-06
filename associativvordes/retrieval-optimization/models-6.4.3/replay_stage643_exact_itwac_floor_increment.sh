#!/usr/bin/env bash
# Apply the pinned Italian contextual lower bound and rerank.
set -euo pipefail
if [ "$#" != 7 ]; then
  echo "usage: $0 PRIOR OWNER FREQ APPROVED_RAW_DIR PACKET PACKET_SHA OUT" >&2
  exit 2
fi
root="$(cd "$(dirname "$0")" && pwd)"
pack="$root/closeout-replay-20261206"
export PYTHONPATH="$root:$pack${PYTHONPATH:+:$PYTHONPATH}"
base="$1"; owner="$2"; freq="$3"; raw="$4"; packet="$5"; delta="$6"; final="$7"
source "$root/replay_stage643_rank_role_inputs.sh"
test ! -e "$final"
mkdir -p "$(dirname "$final")"
stamp="$(mktemp -d "$(dirname "$final")/.stage643-it-frequency.XXXXXXXX")"
trap 'rm -rf -- "$stamp"' EXIT
python "$pack/verify_itwac_reviewed_late_degnamente.py" "$raw" "$packet"
python "$pack/apply_itwac_bnc35_contextual_floors.py" --index "$base/index.sqlite" --delta "$packet" --delta-sha "$delta" --out "$stamp/index.sqlite"
python -c 'from pathlib import Path; import json,sys; p=Path(sys.argv[1]);r=json.loads(p.read_text()); q=dict(r,input_index_sha256=r["input_sha256"],lexeme_changes=r["applied"]); Path(sys.argv[2]).write_text(json.dumps(q,sort_keys=True,ensure_ascii=False)+"\n")' "$stamp/index.json" "$stamp/receipt.json"
rm -- "$stamp/index.json" 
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
