#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
REPO=../interal641/repo/associativvordes
BASE=../interal641/snapshot/base.sqlite
MEM=../interal642/experimental-evidence.sqlite
python plan_model_frequency_evidence_resolution.py --work . --repo "$REPO"
python bind_original_french_book_spelling_caps.py --work . --repo "$REPO" --original Lexique383-original.tsv
python replay_romance_outside_original_subtitle_preimages.py --work . --pkg es-wordlist-original/hermit_frequency_json_ipm6_package.zip --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --src opensubtitles --repo "$REPO"
python audit_wacky_open_competitor_exact_spellings.py --work . --repo "$REPO" --raw wacky
python assess_cross_source_model_frontier.py --work .
python audit_model_index_acceptance_status.py --work . --base "$BASE" --member "$MEM" --repo "$(dirname "$REPO")"
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
python -m unittest test_model_frequency_643.py
