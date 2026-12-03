#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEM=../interal642/experimental-evidence.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
REPO=../interal641/repo/associativvordes
ED=../interal641/kaikki
python verify_english_gcide_first_models.py --work . --base "$BASE" --member "$MEM" --lewis "$LEWIS"
python verify_pfeifer_section_attested_serial_models.py --work . --base "$BASE"
python verify_spanish_dicca_first_models.py --work . --base "$BASE" --member "$MEM" --lewis "$LEWIS"
python bind_dicca_corpus_lexeme_frequency.py --work . --base "$BASE" --repo "$REPO" --native "$ED/es.gz"
python bind_pfeifer_serial_scoped_dlex_frequencies.py --work . --base "$BASE" --repo "$REPO" --native "$ED/de.gz"
bash replay_checkpoint44.sh
