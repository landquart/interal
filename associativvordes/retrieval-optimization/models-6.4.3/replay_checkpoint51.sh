#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEM=../interal642/experimental-evidence.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
REPO=../interal641/repo/associativvordes
WHEEL=raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl
python reopen_development_old_family_alias_routes.py --work . --base "$BASE" --member "$MEM"
python verify_development_alias_candidate_historical_mappings.py --work . --lewis "$LEWIS" --cache "${INTERAL643_ALIAS_CACHE:-/tmp/interal643-alias-direct}" --dicca "${INTERAL643_DICCA_CACHE:-/tmp/interal-dicca}"
python replay_english_and_german_original_subtitle_preimages.py --work . --pkg es-wordlist-original/hermit_frequency_json_ipm6_package.zip --wheel "$WHEEL" --src opensubtitles --repo "$REPO"
python bind_additional_BNC_named_lexical_document_floors.py --work . --base "$BASE" --repo "$REPO" --raw raw-bnc/bnc-clean2.tsv --xml raw-bnc/BNC-XML-2554.zip --wheel "$WHEEL" --native ../interal641/kaikki/en.gz --frontier
bash replay_checkpoint29.sh
python inventory_stage643_exact_remaining_work.py --work .
python -m unittest test_model_frequency_643.py
