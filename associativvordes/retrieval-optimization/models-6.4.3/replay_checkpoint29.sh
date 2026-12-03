#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEMBER=../interal642/experimental-evidence.sqlite
REPO=../interal641/repo/associativvordes
python audit_valor_subtitle_named_context_lower.py --edition 2018 --work . --repo "$REPO"
python verify_german_ag_historical_branches.py --work . --base "$BASE" --member "$MEMBER"
python assemble_exact_model_evidence.py --work . --base "$BASE" --member "$MEMBER"
python bind_reviewed_unique_pos_lexical_profiles.py --work . --base "$BASE" --repo "$REPO"
python assemble_exact_model_evidence.py --work . --base "$BASE" --member "$MEMBER"
python verify_actual_frequency_intervals.py --work . --repo "$REPO"
python prioritize_model_ranking_blockers.py --work .
python assess_cross_source_model_frontier.py --work .
python audit_model_index_acceptance_status.py --work . --base "$BASE" --member "$MEMBER" --repo "$(dirname "$REPO")"
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
