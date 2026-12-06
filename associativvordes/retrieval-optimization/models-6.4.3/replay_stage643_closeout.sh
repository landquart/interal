#!/usr/bin/env bash
# Rebuild from locked inputs, all arguments are absolute file/directory paths.
set -euo pipefail
if [ "$#" != 6 ]; then
  echo "usage: $0 IPM_INDEX OWNER_INDEX FREQUENCY_SQLITE LEXIQUE_TSV LEXIK_TSV_GZ NEW_OUT" >&2
  exit 2
fi
root="$(cd "$(dirname "$0")" && pwd)"
pack="$root/closeout-replay-20261206"
export PYTHONPATH="$root:$pack${PYTHONPATH:+:$PYTHONPATH}"
original="$1"; owner="$2"; freq="$3"; lexique="$4"; lexik="$5"; final="$6"
test ! -e "$final"
mkdir -p "$(dirname "$final")"
stamp="$(mktemp -d "$(dirname "$final")/.stage643-closeout.XXXXXXXX")"
trap 'rm -rf -- "$stamp"' EXIT
python "$root/restore_stage643_locked_projection.py" --base "$original" --owner "$owner" --out "$stamp/base"
python "$pack/prepare_rank_closeout_queue.py" --index "$stamp/base/index.sqlite" --frequency "$freq" --out "$stamp/base-queue.jsonl.gz"
mkdir "$stamp/batches"
batch_args=()
while IFS=$'\t' read -r sha name extra; do
  [[ "$sha" =~ ^[a-f0-9]{64}$ && "$name" =~ ^[a-z0-9-]+[.]jsonl[.]gz$ && -z "$extra" ]] || { echo "Invalid reviewed packet manifest" >&2; exit 1; }
  packet="$pack/$name"
  if [[ ! -f "$packet" ]]; then
    cat "$packet".part-* > "$stamp/batches/$name"
    packet="$stamp/batches/$name"
  fi
  batch_args+=(--batch "$sha" "$packet")
done < "$pack/model-packets.tsv"
test "${#batch_args[@]}" -gt 0
python "$root/apply_stage643_verified_increment.py" --index "$stamp/base/index.sqlite" --receipt "$stamp/base/receipt.json" --owner "$owner" --queue "$stamp/base-queue.jsonl.gz" --out "$stamp/applied" "${batch_args[@]}"
rm -f -- "$stamp/base/index.sqlite"
python "$pack/prepare_rank_closeout_queue.py" --index "$stamp/applied/index.sqlite" --frequency "$freq" --out "$stamp/remaining.jsonl.gz"
python "$pack/bind_hered_lexique.py" --index "$stamp/applied/index.sqlite" --base "$owner" --raw "$lexique" --wiki "$lexik" --out "$stamp/with-hered.sqlite"
rm -f -- "$stamp/applied/index.sqlite"
cat "$pack"/fr-ipm-exact.jsonl.gz.part-* > "$stamp/fr-ipm-exact.jsonl.gz"
python "$pack/stage643_fr_lexical_ipm.py" apply --index "$stamp/with-hered.sqlite" --delta "$stamp/fr-ipm-exact.jsonl.gz" --delta-sha b9e97a735912503a4edb4e184108a635f1d85fc63150dff91d3535d91ea65684 --out "$stamp/with-fr.sqlite"
rm -f -- "$stamp/with-hered.sqlite"
cat "$pack"/es-ipm-exact.jsonl.gz.part-* > "$stamp/es-ipm-exact.jsonl.gz"
python "$pack/apply_es_corpus_ipm.py" --index "$stamp/with-fr.sqlite" --delta "$stamp/es-ipm-exact.jsonl.gz" --delta-sha 4d88e1037bccd9d0e88dfeca6fd3b5f46cab91ddd980beecd794e5a29eb3fcb4 --out "$stamp/with-es.sqlite"
rm -f -- "$stamp/with-fr.sqlite"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-es.sqlite" --delta "$pack/stage643-itwac-exact.jsonl.gz" --delta-sha 96d2517e3210afc4b8fa55b37a87fa50e4065a7d8158c7ca69564b120f4253da --out "$stamp/with-it.sqlite"
rm -f -- "$stamp/with-es.sqlite"
cat "$pack"/ru-ipm-exact.jsonl.gz.part-* > "$stamp/ru-ipm-exact.jsonl.gz"
python "$pack/apply_sharoff_ru_ipm.py" --index "$stamp/with-it.sqlite" --delta "$stamp/ru-ipm-exact.jsonl.gz" --delta-sha a65a4d04f22d0d8714495514806d3c2e79251546bffb0cfe257396a0e4a3a8df --out "$stamp/with-ru.sqlite"
rm -f -- "$stamp/with-it.sqlite"
python "$pack/apply_dlexdb_ipm.py" --index "$stamp/with-ru.sqlite" --delta "$pack/stage643-dlexdb-exact.jsonl.gz" --delta-sha 1f39d7340adb5b8ef6b704725b139ac566a9a66e23e95ffa83774271692ea54a --out "$stamp/with-de.sqlite"
rm -f -- "$stamp/with-ru.sqlite"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-de.sqlite" --delta "$pack/stage643-itwac-exact-2.jsonl.gz" --delta-sha 50b90fc07b7c91ac958216ae9029e63520900b9631f2f4304a6e53c47f104c22 --out "$stamp/with-it-2.sqlite"
rm -f -- "$stamp/with-de.sqlite"
python "$pack/stage643_fr_lexical_ipm.py" apply --index "$stamp/with-it-2.sqlite" --delta "$pack/fr-ipm-exact-2.jsonl.gz" --delta-sha 821e0a3c752812f96526fb82c8346626f52acc0cc4e8ef975f75769cb29cb856 --out "$stamp/with-fr-2.sqlite"
rm -f -- "$stamp/with-it-2.sqlite"
python "$pack/apply_es_corpus_ipm.py" --index "$stamp/with-fr-2.sqlite" --delta "$pack/es-ipm-exact-2.jsonl.gz" --delta-sha 7e6e17cb972ea580d3c4990e8880afc0e81b0036ae6edf3e89684f1184821de4 --out "$stamp/with-es-2.sqlite"
rm -f -- "$stamp/with-fr-2.sqlite"
python "$pack/stage643_fr_lexical_ipm.py" apply --index "$stamp/with-es-2.sqlite" --delta "$pack/fr-ipm-exact-3.jsonl.gz" --delta-sha f5387456bb70bdffb53cbbc8d02a1b0b763ea2cd0f79aa28a639996f37283efe --out "$stamp/with-fr-3.sqlite"
rm -f -- "$stamp/with-es-2.sqlite"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-fr-3.sqlite" --delta "$pack/stage643-itwac-exact-3.jsonl.gz" --delta-sha e4e570d7583fe515666d42cf485d5e4ba309befef02aee4d7d9fb78d6afb00ea --out "$stamp/with-it-3.sqlite"
rm -f -- "$stamp/with-fr-3.sqlite"
python "$pack/stage643_fr_lexical_ipm.py" apply --index "$stamp/with-it-3.sqlite" --delta "$pack/fr-ipm-exact-4.jsonl.gz" --delta-sha 6389bdde1a38f6f0d27f6fca17081229afa01696bbd39fdd661dd282aa37b89f --out "$stamp/with-fr-4.sqlite"
rm -f -- "$stamp/with-it-3.sqlite"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-fr-4.sqlite" --delta "$pack/stage643-itwac-exact-4.jsonl.gz" --delta-sha 9156d2e894cb21819d99d413c3477cf8cb16eb217a607cbbed2a0a777f005cc9 --out "$stamp/with-it-4.sqlite"
rm -f -- "$stamp/with-fr-4.sqlite"
python "$pack/apply_es_corpus_ipm.py" --index "$stamp/with-it-4.sqlite" --delta "$pack/es-ipm-exact-3.jsonl.gz" --delta-sha e8bf3ce52c1ab63dbbdd38bb83d3ecc3a17e4fc1d14a98a2fa51dcd16646b358 --out "$stamp/with-es-3.sqlite"
rm -f -- "$stamp/with-it-4.sqlite"
python "$pack/apply_es_corpus_ipm.py" --index "$stamp/with-es-3.sqlite" --delta "$pack/es-ipm-exact-4.jsonl.gz" --delta-sha 26b9e448a60228f070107346b675d6ad02ee515cf3dc2f93a348947390d5680d --out "$stamp/with-es-4.sqlite"
rm -f -- "$stamp/with-es-3.sqlite"
cat "$pack"/stage643-itwac-exact-fused.jsonl.gz.part-* > "$stamp/stage643-itwac-exact-fused.jsonl.gz"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-es-4.sqlite" --delta "$stamp/stage643-itwac-exact-fused.jsonl.gz" --delta-sha 8a9ab8c95465083541803b314ab92d711feda59f557ee53e6b0f459bf9ff05aa --out "$stamp/with-it-fused.sqlite"
rm -f -- "$stamp/with-es-4.sqlite"
cat "$pack"/stage643-itwac-exact-8.jsonl.gz.part-* > "$stamp/stage643-itwac-exact-8.jsonl.gz"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-it-fused.sqlite" --delta "$stamp/stage643-itwac-exact-8.jsonl.gz" --delta-sha 7efe326af12babfa20335d19d60362987327ff11513ed28ff8535bead00792b7 --out "$stamp/with-it-8.sqlite"
rm -f -- "$stamp/with-it-fused.sqlite"
python "$pack/apply_itwac_contextual_lexical_floors.py" --index "$stamp/with-it-8.sqlite" --delta "$pack/itwac-contextual-floor-packet.jsonl.gz" --delta-sha 64e1c8005fc15fe7a7a78fa71fe06724a3213eda857bf55ce772ea207e200cc0 --control "$pack/itwac-contextual-floor-corpus-controls.json" --control-sha 8f0cc9d2cfacb82d57175784a2e624aa3670cc97ab13792a70861c8494701966 --out "$stamp/with-it-context.sqlite"
rm -f -- "$stamp/with-it-8.sqlite"
python "$pack/apply_bnc_verified_contextual_floor.py" --index "$stamp/with-it-context.sqlite" --delta "$pack/bnc-provenance-contextual-floor-proof.json" --delta-sha 55b86f5ea4e384899cc145c1206a58e21a11aeae03ec963ab6527cd091c323fd --out "$stamp/with-bnc-provenance.sqlite"
rm -f -- "$stamp/with-it-context.sqlite"
cat "$pack"/bnc-six-document-floors.json.gz.part-* > "$stamp/bnc-six-document-floors.json.gz"
python "$pack/apply_bnc_six_document_floors.py" --index "$stamp/with-bnc-provenance.sqlite" --delta "$stamp/bnc-six-document-floors.json.gz" --delta-sha 274090b31ede3916406e66806d080b99769847a28b7c44464c5d28330dc88ec1 --out "$stamp/with-bnc-six.sqlite"
rm -f -- "$stamp/with-bnc-provenance.sqlite"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-bnc-six.sqlite" --delta "$pack/it-dic-benedizione-exact-ipm.jsonl.gz" --delta-sha 2e236c1ea32153fbfff119a02f95ce02c50fa6204d6787810d74e8108e2828aa --out "$stamp/with-it-bene.sqlite"
rm -f -- "$stamp/with-bnc-six.sqlite"
python "$pack/apply_itwac_linked_profiles.py" --index "$stamp/with-it-bene.sqlite" --owner "$owner" --delta "$pack/it-dic-shared-source-controls.json" --out "$stamp/with-it-shared.sqlite"
rm -f -- "$stamp/with-it-bene.sqlite"
python "$pack/apply_itwac_ipm.py" --index "$stamp/with-it-shared.sqlite" --delta "$pack/it-four-extra-exact-points.jsonl.gz" --delta-sha 368e2727220675570933275d3d1c53cfc709d3060259d3657ad13127e0021f47 --out "$stamp/with-it-four-extra.sqlite"
rm -f -- "$stamp/with-it-shared.sqlite"
python "$pack/apply_itwac_strict_lower.py" --index "$stamp/with-it-four-extra.sqlite" --delta "$pack/it-dic-strict-contextual-floor-packet.jsonl.gz" --delta-sha 2b3e28e4883fc7950fcb2a05e4a728fd9e2462964a5faf26321d7b02c7242695 --control "$pack/it-dic-strict-contextual-controls.json" --control-sha a4ef7dbd837fe30ff41897bc02a283d62e2ba8cb9969f1271d3cd10184d9bdb3 --extra-control "$pack/it-dic-strict-extra-lower-controls.json" --out "$stamp/with-it-strict-lower.sqlite"
rm -f -- "$stamp/with-it-four-extra.sqlite"
python "$pack/stage643_fr_lexical_ipm.py" apply --index "$stamp/with-it-strict-lower.sqlite" --delta "$pack/fr-fourteen-fused-exact-points.jsonl.gz" --delta-sha f2f7fef0dc9abf51b6f2f4a59996bca14e293cfe5bac5e99e4004ef031c63c4f --out "$stamp/with-fr-fused.sqlite"
rm -f -- "$stamp/with-it-strict-lower.sqlite"
python "$pack/apply_dlex_typed_subset.py" --index "$stamp/with-fr-fused.sqlite" --delta "$pack/dlexdb-v2-seven-applied-evidence.json.gz" --delta-sha 26095fc057c02614af4bad27967e3e807c9de19ce95cdf53477793400fc55f46 --out "$stamp/with-de-v2-seven.sqlite"
rm -f -- "$stamp/with-fr-fused.sqlite"
cat "$pack"/ruwac-exact-adjectives.jsonl.gz.part-* > "$stamp/ruwac-exact-adjectives.jsonl.gz"
python "$pack/apply_sharoff_ru_ipm.py" --index "$stamp/with-de-v2-seven.sqlite" --delta "$stamp/ruwac-exact-adjectives.jsonl.gz" --delta-sha a7134b95d3b7b8b7ddab642703f0167f07730741abe61bc0e3f616234a41ce5c --out "$stamp/with-ruwac-adj.sqlite"
rm -f -- "$stamp/with-de-v2-seven.sqlite"
cat "$pack"/sharoff-exact-remaining-nouns-and-verbs.jsonl.gz.part-* > "$stamp/sharoff-exact-nominal-verbal.jsonl.gz"
python "$pack/apply_sharoff_ru_ipm.py" --index "$stamp/with-ruwac-adj.sqlite" --delta "$stamp/sharoff-exact-nominal-verbal.jsonl.gz" --delta-sha bb80289ec6ecd2109865cae79e604b81315b6270b87add828062a4092f2ed588 --out "$stamp/with-sharoff-remaining.sqlite"
rm -f -- "$stamp/with-ruwac-adj.sqlite"
cat "$pack"/dlexdb-v2-eighteen-broad-evidence.json.gz.part-* > "$stamp/dlexdb-v2-eighteen-broad-evidence.json.gz"
python "$pack/apply_dlex_typed_subset.py" --index "$stamp/with-sharoff-remaining.sqlite" --delta "$stamp/dlexdb-v2-eighteen-broad-evidence.json.gz" --delta-sha afc1760f77c293bca495bf3d0f2e9a8736157879c34778bbc45f817dd7325241 --out "$stamp/with-de-v2-eighteen.sqlite"
rm -f -- "$stamp/with-sharoff-remaining.sqlite"
cat "$pack"/fr-mass-strict-and-display.jsonl.gz.part-* > "$stamp/fr-mass-strict-and-display.jsonl.gz"
python "$pack/stage643_fr_lexical_ipm.py" apply --index "$stamp/with-de-v2-eighteen.sqlite" --delta "$stamp/fr-mass-strict-and-display.jsonl.gz" --delta-sha 8f366425c39b8cb6432b5b166f4feba0c9fe64f666a1f7dd7efbe6096da120ca --out "$stamp/with-fr-mass.sqlite"
rm -f -- "$stamp/with-de-v2-eighteen.sqlite"
python "$pack/apply_replay175_contextual_floors.py" --index "$stamp/with-fr-mass.sqlite" --delta "$pack/itwac-replay175-contextual-floors.jsonl.gz" --delta-sha abe4dc88451889aee2e5b451c33ac97ddec5e044aa30384a6d3de8bb0cdb89b4 --out "$stamp/index.sqlite"
rm -f -- "$stamp/with-fr-mass.sqlite"





cat "$pack"/newmodel-documentary-frontier-overlay.jsonl.gz.part-* > "$stamp/documentary-outside.jsonl.gz"
cat "$pack"/four-lane-documentary-overlay.jsonl.gz.part-* > "$stamp/extended-outside.jsonl.gz"
cat "$pack"/extended-corpus-ceilings.jsonl.gz.part-* > "$stamp/extended-ceilings.jsonl.gz"
python "$pack/rank_closeout_frequency.py" --index "$stamp/index.sqlite" --queue "$stamp/remaining.jsonl.gz" --frequency "$freq" \
 --outside "$root/cross-source-model-frontier-ranking.jsonl.gz" --documentary-outside "$stamp/documentary-outside.jsonl.gz" --documentary-ceilings "$pack/documentary-exact-spelling-ceilings.jsonl.gz" --extended-outside "$stamp/extended-outside.jsonl.gz" --extended-ceilings "$stamp/extended-ceilings.jsonl.gz" --inherited-role-gate "$pack/exact-inherited-role-methodology-review.json.gz" --heritage-delta "$root/owner-model-review.jsonl.gz" \
 --protected-aliases "$pack/protected-aliases-1.json" --ordinary-aliases "$pack/exact-owner-archive-aliases.jsonl.gz" --model-aliases "$pack/reviewed-latin-model-aliases-1.json" --out "$stamp/rank"
python "$pack/plan_remaining_closeout.py" --index "$stamp/index.sqlite" --owner "$owner" --queue "$stamp/remaining.jsonl.gz" --rank "$stamp/rank" --base-role "$pack/es-criar-base-role.jsonl.gz" --base-role "$pack/es-anima-base-role.jsonl.gz" --base-role "$pack/es-fierro-base-role.jsonl.gz" --base-role "$pack/es-fundo-base-role.jsonl.gz" --base-role "$pack/es-critical-base-role.jsonl.gz" --base-role "$pack/fr-tisser-base-role.jsonl.gz" --base-role "$pack/es-owner-don-and-plural-base-role.jsonl.gz" --base-role "$pack/es-rene-clitic-participle-base-role.jsonl.gz" --base-role "$pack/es-simil-unmarked-base-role.jsonl.gz" --base-role "$pack/es-four-final-base-role.jsonl.gz" --base-role "$pack/es-diciente-base-role.jsonl.gz" --out "$stamp/plan"
mv -T -- "$stamp" "$final"
trap - EXIT
