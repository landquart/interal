#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
BASE=../interal641/snapshot/base.sqlite
MEMBER=../interal642/experimental-evidence.sqlite
test -f gcide-0.54.tar.xz || curl -fsSLo gcide-0.54.tar.xz https://ftp.gnu.org/gnu/gcide/gcide-0.54.tar.xz
python audit_english_gcide_historical_cues.py --work . --source gcide-0.54.tar.xz --lewis "$LEWIS"
python verify_english_gcide_first_models.py --work . --base "$BASE" --member "$MEMBER" --lewis "$LEWIS"
bash replay_checkpoint29.sh # reassemble previously verified immutable upstream receipts
REPO=../interal641/repo/associativvordes
python read_public_bnc_xml_tagged_profiles.py --work . --edition raw-bnc/BNC-XML-2554.zip --surface raw-bnc/bnc-clean2.tsv --repo "$REPO" --names local,question,action,position,station,natural,attention,contribution,active,construction,mental,opposition,nation,consequence,distribution,tradition,intention,extension,extensive,motion
python replay_bnc_spacy_lookups.py --priority --work . --raw raw-bnc/bnc-clean2.tsv --approved "$REPO/frequency lists/en/bnc-clean2.lemmatized_spacy_ipm6.json" --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl
