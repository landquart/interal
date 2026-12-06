# Choose the exact approved role rules already pinned by a ranked predecessor.
# Source from another replay after assigning base and pack. No fallback on an
# unknown receipt or new policy. Old snapshots without an explicit gate use v3.
role_gate="$pack/exact-inherited-role-methodology-review.json.gz"
role_plan_args=()
if [[ -f "$base/rank/receipt.json" ]]; then
  predecessor_gate="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["inputs"].get("inherited_role_gate",""))' "$base/rank/receipt.json")"
  case "$predecessor_gate" in
    ""|"$(sha256sum "$role_gate" | cut -d' ' -f1)") ;;
    b6c706e93d58517044c9dcac5954a2d457b421493b7d2b0e43c87a2477a15c7c)
      role_gate="$pack/exact-inherited-role-methodology-review-v4.json.gz"
      test "$(sha256sum "$role_gate" | cut -d' ' -f1)" = "$predecessor_gate"
      role_plan_args=(--base-role "$pack/it-donare-exact-base-role.jsonl.gz" --rank-role-gate "$role_gate")
      ;;
    2d36cd85fed179dcdb00a7be200ff4697fbabb7c7e4b665d9d0819afb39da5ca)
      role_gate="$pack/exact-inherited-role-methodology-review-v5.json.gz"
      test "$(sha256sum "$role_gate" | cut -d' ' -f1)" = "$predecessor_gate"
      role_plan_args=(--base-role "$pack/it-donare-exact-base-role.jsonl.gz" --rank-role-gate "$role_gate")
      ;;
    62dc689dff275b9de27a20098af9d549160bd96dc72a80ee52ea6883e5fe2f36)
      role_gate="$pack/exact-inherited-role-methodology-review-v6.json.gz"
      test "$(sha256sum "$role_gate" | cut -d' ' -f1)" = "$predecessor_gate"
      role_plan_args=(--base-role "$pack/it-donare-exact-base-role.jsonl.gz" --rank-role-gate "$role_gate")
      ;;
    *) echo "Unsupported inherited-role pin on predecessor" >&2; exit 1 ;;
  esac
fi
outside_rank_args=()
if [[ -f "$base/rank/receipt.json" ]]; then
  predecessor_alias="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["inputs"].get("outside_grammatical_alias",""))' "$base/rank/receipt.json")"
  case "$predecessor_alias" in
    "") ;;
    6a4295025566bebe1bff1786809c0fdf3c2bc72a81f9eef10420a93bd41c36c0)
      alias_packet="$pack/fr-habitante-3948-canonical-alias-review.jsonl.gz"
      test "$(sha256sum "$alias_packet" | cut -d' ' -f1)" = "$predecessor_alias"
      outside_rank_args=(--outside-grammatical-alias "$alias_packet")
      ;;
    401a49ff3faac7134789e438909eded57dabda047a318245f9593c727316401c)
      alias_packet="$pack/fr-two-outside-noun-canonical-aliases.jsonl.gz"
      test "$(sha256sum "$alias_packet" | cut -d' ' -f1)" = "$predecessor_alias"
      outside_rank_args=(--outside-grammatical-alias "$alias_packet")
      ;;
    *) echo "Unsupported outside grammatical alias pin on predecessor" >&2; exit 1 ;;
  esac
fi
if [[ -f "$base/rank/receipt.json" ]]; then
  predecessor_ceiling="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["inputs"].get("late_outside_source_ceiling",""))' "$base/rank/receipt.json")"
  case "$predecessor_ceiling" in
    "") ;;
    bc0a6422b5300a87ccc08f361c39fabee4b07cbd2afb3d84559c9a8fe4caf218)
      source_bound="$pack/fr-puritaine-exact-approved-book-upper.jsonl.gz"
      test "$(sha256sum "$source_bound" | cut -d' ' -f1)" = "$predecessor_ceiling"
      outside_rank_args+=(--late-outside-source-ceiling "$source_bound")
      ;;
    *) echo "Unsupported later source ceiling pin on predecessor" >&2; exit 1 ;;
  esac
fi
