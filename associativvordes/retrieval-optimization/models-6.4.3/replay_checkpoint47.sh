#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
REPO=../interal641/repo/associativvordes
ED=../interal641/kaikki
python verify_russian_vasmer_classical_model_chains.py --work . --base "$BASE" --source 'vasmer-master(1).zip' --lewis "$LEWIS"
python bind_russian_vasmer_frequency_lanes.py --work . --base "$BASE" --repo "$REPO" --native "$ED/ru.gz"
python bind_additional_BNC_named_lexical_document_floors.py --work . --base "$BASE" --repo "$REPO"   --raw raw-bnc/bnc-clean2.tsv --xml raw-bnc/BNC-XML-2554.zip   --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --native "$ED/en.gz"
bash replay_checkpoint46.sh
