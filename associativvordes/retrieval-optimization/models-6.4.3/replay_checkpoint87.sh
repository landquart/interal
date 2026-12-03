#!/usr/bin/env bash
# The narrowly scoped outside evidence changes no archive membership or archived lexical F.
set -euo pipefail
cd "$(dirname "$0")"
repo=../interal641/repo/associativvordes
INTERAL643_DEFER_UPDATED_TESTS=1 bash replay_checkpoint86.sh
if [[ "${INTERAL643_REUSE_SIGNED_SECURUS_OUTSIDE:-0}" == 0 ]]; then
    python verify_french_securus_outside_book_wiki_bounds.py --work . --repo "$repo" \
        --lexique Lexique383-original.tsv --lexik 'lexik_lemmes.tsv(1).gz' \
        --pdf "${INTERAL643_PINNED_MLW_PDF_DIRECTORY:?need original BAdW PDF directory}/mlw-03.pdf" \
        --editors "${INTERAL643_PINNED_PRIMARY_GLOSS_DE_RU_DIRECTORY:?set pinned exact outside TLFi editor snapshots}"
fi
python assess_cross_source_model_frontier.py --work .
python compile_strict_rank_evidence_worklist.py --work .
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$repo")"
if [[ -n "${INTERAL643_VERIFIED_BASELINE86:-}" ]]; then
    python verify_scoped_lexical_non_regression.py --work . --baseline "$INTERAL643_VERIFIED_BASELINE86" --baseline-commit 75b72baec15736b22fe0bee9e5d62e4d0ef0934a
fi
if [[ "${INTERAL643_DEFER_UPDATED_TESTS:-0}" == 0 ]]; then python -m unittest test_model_frequency_643.py; fi
