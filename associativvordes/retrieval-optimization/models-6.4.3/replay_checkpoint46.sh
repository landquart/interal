#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEM=../interal642/experimental-evidence.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
REPO=../interal641/repo/associativvordes
CACHE=/tmp/interal-treccani
# Consume the fixed 518 cached-article snapshot witness already exported in
# this checkpoint; exact scopes/hashes are passed to the formation verifier.
python verify_treccani_full_exact_formation_lanes.py --work . --base "$BASE" --lewis "$LEWIS"
python bind_italian_treccani_corpus_lanes.py --expanded --work . --base "$BASE" --repo "$REPO"     --morph it-morph/official.tgz --mod ../interal641/kaikki/it.gz --native ../review-inputs/stage641-native-sources/it-native.gz
python verify_italian_strig_named_exact_scopes.py --work . --base "$BASE" --lewis "$LEWIS" --cache "$CACHE"
python verify_italian_ricostringere_model_boundary.py --work . --cache "$CACHE"
python check_strig_italian_named_competitor.py --work . --repo "$REPO"     --pkg es-wordlist-original/hermit_frequency_json_ipm6_package.zip     --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --src opensubtitles --itwac wacky/it.7z --cache "$CACHE"
STAGE643_USE_LATIN=1 bash replay_checkpoint44.sh
