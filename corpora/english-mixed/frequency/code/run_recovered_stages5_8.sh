#!/usr/bin/env bash
# Continue Stages 5–8 from the certified Stage 2 stream and compatible model receipts.
set -euo pipefail
P="$1";B="$2";E="$P/evidence";K="$P/state/code";INDEX="$B/recovery/agent-index"
export PYTHONPATH="$B/toolkit/vendor:$K" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$B/final-frequency" "$B/stage3"
cd "$B/final-frequency"
exec 8>phase5-8.lock
if ! flock -n 8; then echo 'The final continuation already runs'; exit 0; fi
mkdir -p stage5 counts stage6 stage7 stage8
S2="$P/state/final-shards"; S4="$B/stage4/fast"; S4M="$S4/engine-lock.json"
L="$B/agent-lexicon/effective/english-evidence.sqlite"; G="$P/state/blind"
cp "$E/models-lock.json" "$B/stage3/models-lock.json"
while [ ! -s "$S4M" ] || [ ! -s "$L" ] || [ ! -s "$E/kaikki-effective-evidence.json" ]; do sleep 8; done
python - "$E/kaikki-effective-evidence.json" "$L" <<'PY'
import sys,json,hashlib
r=json.load(open(sys.argv[1]));h=hashlib.file_digest(open(sys.argv[2],'rb'),'sha256').hexdigest()
if h!=r['effective_evidence_sha256']:raise ValueError('effective evidence file reconstructed with unexpected hash')
print(json.dumps({'effective_wiktextract_head_support_keys':r['eligible_additional_supported_lemma_pos'],'sha256':h}))
PY
if [[ ! -s stage5/stage5-manifest.json ]]; then
 python "$K/audit_stage5_final.py" --annotations "$S4" --patches stage5 --counts counts --lexicon "$L" --workers 2 --watch --required-blocks 544 --rules contract_negation contract_modal_stem fixed_aux_clitic s_been s_being d_distinct_participle d_have_infinitive possessive_clitic by_all_no_means 2>&1 | tee -a "$P/state/final-stage5.log"
fi
if [[ ! -s stage6/stage6-receipt.json ]]; then
 w="$(mktemp -d "$B/checkpoints/final-reduction-XXXXXXXX")"
 python "$K/reduce_stage6.py" --counts counts --stage5 stage5 --stage2-manifest "$S2/clean-manifest.json" --out stage6 --db "$w/count.sqlite" 2>&1 | tee -a "$P/state/final-stage6.log"
fi
(
 if [ ! -e stage7/genre-sensitivity.json ]; then
  python "$K/genre_sensitivity.py" stage6 stage7/genre-sensitivity.json
 fi
 if [ ! -e stage7/production-coverage.json ]; then
  python "$E/compare_stage7.py" --stage6 stage6/accepted-lemma-pos.tsv --index "$INDEX/active-family-en.members.tsv.zst" --out stage7/production-coverage
 fi
 if [ ! -e stage7/development-coverage.json ]; then
  python "$E/compare_stage7.py" --stage6 stage6/accepted-lemma-pos.tsv --index "$INDEX/development-D415.en.tsv" --source-kind DEVELOPMENT_D415 --out stage7/development-coverage
 fi
) > "$P/state/final-index-and-sensitivity.log" 2>&1 &
COVERAGE=$!
while [ ! -s "$E/stage7-blind-recovery-receipt.json" ]; do sleep 8; done
if [[ ! -s stage7/mechanical-and-blind.json ]]; then
 python "$K/verify_stage7.py" --stage2 "$S2" --stage4 "$S4" --stage5 stage5 --stage6 stage6 --blind "$G" --lexicon "$L" --out stage7 --frequency-review-dir stage7/frequency-review --workers 5 2>&1 | tee -a "$P/state/final-stage7.log"
fi
wait "$COVERAGE"
if [[ ! -s stage8/release-receipt.json ]]; then
 ARGS=()
 if [ -f "$E/charlm-in-domain-dev.json" ]; then ARGS+=(--experiments "$E/charlm-in-domain-dev.json"); fi
 python "$K/export_stage8.py" --stage2 "$S2" --stage3 "$B/stage3" --stage5 stage5 --stage6 stage6 --stage7 stage7 --out stage8 \
   --index-production-summary stage7/production-coverage.json --index-development-summary stage7/development-coverage.json "${ARGS[@]}" 2>&1 | tee -a "$P/state/final-stage8.log"
fi
printf 'Mechanically verified experimental archive ready. Supplementary review is not inferred automatically.\n'

