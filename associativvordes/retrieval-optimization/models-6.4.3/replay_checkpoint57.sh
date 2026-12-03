#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BASE=../interal641/snapshot/base.sqlite
MEMBER=../interal642/experimental-evidence.sqlite
REPO=../interal641/repo/associativvordes
ED=../interal641/kaikki
LEWIS=../review-inputs/stage641-native-sources/lewis-short.xml
PRIOR=${INTERAL643_REPLAY56_PRIVATE_SNAPSHOT:-checkpoint56-prior-structural}
python bind_bnc_document_verified_per_word_strata.py --work . --base "$BASE" --repo "$REPO" --raw raw-bnc/bnc-clean2.tsv --old raw-bnc/bnc-doc.num.xz --xml raw-bnc/BNC-XML-2554.zip --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --native "$ED/en.gz"
bash replay_checkpoint29.sh
python rebase_frequency_only_leader_comparisons.py --work . --prior "$PRIOR"
python plan_model_frequency_evidence_resolution.py --work . --repo "$REPO"
python bind_original_french_book_spelling_caps.py --work . --repo "$REPO" --original Lexique383-original.tsv
python audit_italian_external_clitic_forms.py --work . --ed "$ED" --morph it-morph/official.tgz
python trace_french_strig_open_con_competition.py --work . --base "$BASE" --member "$MEMBER" --book Lexique383-original.tsv --repo "$REPO" --lewis "$LEWIS" --native "$ED/fr.gz"
python assess_cross_source_model_frontier.py --work .
python audit_model_index_acceptance_status.py --work . --base "$BASE" --member "$MEMBER" --repo "$(dirname "$REPO")"
python compile_stage643_acceptance_readiness.py --work . --repo "$(dirname "$REPO")"
python inventory_stage643_exact_remaining_work.py --work .
python compare_owner_registry_snapshot_to_verified_models.py --work . --base "$BASE" --owner '../review-inputs/Interal_180_etap02_final подправлено.docx'
python -m unittest test_model_frequency_643.py
