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
cat "$pack"/exact-graph-es-branches-delta.jsonl.gz.part-* > "$stamp/es-branches-delta.jsonl.gz"
cat "$pack"/exact-es-repeated-source-delta.jsonl.gz.part-* > "$stamp/es-repeated-source-delta.jsonl.gz"
python "$root/restore_stage643_locked_projection.py" --base "$original" --owner "$owner" --out "$stamp/base"
python "$pack/prepare_rank_closeout_queue.py" --index "$stamp/base/index.sqlite" --frequency "$freq" --out "$stamp/base-queue.jsonl.gz"
python "$root/apply_stage643_verified_increment.py" --index "$stamp/base/index.sqlite" --receipt "$stamp/base/receipt.json" --owner "$owner" --queue "$stamp/base-queue.jsonl.gz" --out "$stamp/applied" \
 --batch bd14452d344bea94dcceb86a87f9e8ff465a1cc77818ef508a568a2639f7695e "$pack/graph-exact-delta.jsonl.gz" \
 --batch 5c076f842d7b33e00b301d3fe2b4250e9b3af82e9ddd01902d2be0d50c788de2 "$pack/spanish-exact-recipient-model-delta.jsonl.gz" \
 --batch 814366d18c081ca130e96f58043c054f822dada358bc64ee18278ce58a3fb2bf "$pack/italian-exact-recipient-model-delta.jsonl.gz" \
 --batch 29a12fc4b7e581ad92e971e308c5fe7ed5c9c73c142e4dd8c0b2311bcbfa7bb6 "$pack/direct-base-reviewed.jsonl.gz" \
 --batch f8ee1a3ca2c25654d132dc430ffb783d49882d1b8421a18e135e0eb611f45489 "$pack/exact-graph-parent-model-delta.jsonl.gz" \
 --batch 4c63f4a07365d2a9118b29dbca943fff787ae2af5888f277464513365b009a6d "$pack/exact-graph-parent2-model-delta.jsonl.gz" \
 --batch 8026e2b65260404db1ec1c445e7e93bb57f1891943d86c100606825e03537ac7 "$pack/exact-es-native-article-model-delta.jsonl.gz" \
 --batch 9895749e996ea45c0b6b85aef8a349d17de6ef2e429e4bc3a960daf543279a66 "$pack/direct-lexical-nominalization-delta.jsonl.gz" \
 --batch 8c238cf9df47edb65730ae5bea671d1e61cd2ced7d00e981ec2932f93e361754 "$pack/exact-graph-fr-it-delta.jsonl.gz" \
 --batch fc0cee99d9b171a36550d79de073b6221f85f73803dee0ca47656158ad3a7ab2 "$stamp/es-branches-delta.jsonl.gz" \
 --batch 354b45f2d529c57110e545122040f81bd77df10f97e639983ee22ad100f038c9 "$stamp/es-repeated-source-delta.jsonl.gz" \
 --batch ce044af9690a1d8b1caeb1a6b238dc19409ba7202fa4cc9feb72a394a4e043e8 "$pack/es-restored.jsonl.gz" \
 --batch b65a4927fd6673fb6465901bee1d1457bf5533ed195bb80d9684ca50b4831d89 "$pack/it-restored.jsonl.gz" \
 --batch c33bc75ecf5af537b3c371a5f18499f61cc2c0387ca7bba84753cfa3a0a9b841 "$pack/sentido-restored-delta.jsonl.gz" \
 --batch 40b1a81856596db0b9814e3ab6094ac43b771d7968095624ac2bef374db87c13 "$pack/direct-minor-next4-delta.jsonl.gz" \
 --batch 890c396bbe30e2cb6a41f26500206d50910af0b38785668efe4a44bea0b728a9 "$pack/pane-restored-delta.jsonl.gz" \
 --batch 839d4bfbc8d195076536c10fb9069ad5963c510377bcd0a43008667eb6af5842 "$pack/prefix-restored-delta.jsonl.gz" \
 --batch 2ae300904285b9a315fdb1aebde322bc2535aabdfeadb511e47254fac5e89f1e "$pack/prefix-english-restored-delta.jsonl.gz" \
 --batch 69031ed4298ee00b578dab7f517a06c4d57fa196b9ec0c5f202cc94cc1e90cf9 "$pack/trah-restored-delta.jsonl.gz" \
 --batch e217922f3a17a1f615fc038e4bce7156d30219a67e767a0fb061a9ead6797bdd "$pack/fr-pan-carn-delta.jsonl.gz" \
 --batch 137156638a8cc14d7d01be0b6312d09eb8e0529fb12680434ea29f9a2f14ef53 "$pack/manu-restored-delta.jsonl.gz" \
 --batch 56dc534efdc89e49a402e01b42bc74ebc16d575725aae2084329c6ead08dfda7 "$pack/son-sign-restored-delta.jsonl.gz" \
 --batch 854447b9c94a7f3cb5ceda3b8effac3aa91db01a69c19130f06e6d7663549139 "$pack/fr-reg-regul-delta.jsonl.gz" \
 --batch 028bb52f07d4be641077e350aee5672718ff10eb2238a9309864dfdda11fc1b9 "$pack/pon-pend-fac-restored-delta.jsonl.gz" \
 --batch 41ab7531f8483a9c49511dc3feaefa1afccdb216fdcb6072c3beaff355010536 "$pack/es-curr-restored-delta.jsonl.gz" \
 --batch ca20439565c975825e1db3b273e071d95291524c9aa6eee91844fb83a5f55d38 "$pack/fr-manu-ven-solu-delta.jsonl.gz"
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
python "$pack/apply_sharoff_ru_ipm.py" --index "$stamp/with-it.sqlite" --delta "$stamp/ru-ipm-exact.jsonl.gz" --delta-sha a65a4d04f22d0d8714495514806d3c2e79251546bffb0cfe257396a0e4a3a8df --out "$stamp/index.sqlite"
rm -f -- "$stamp/with-it.sqlite"
python "$pack/rank_closeout_frequency.py" --index "$stamp/index.sqlite" --queue "$stamp/remaining.jsonl.gz" --frequency "$freq" \
 --outside "$root/cross-source-model-frontier-ranking.jsonl.gz" --heritage-delta "$root/owner-model-review.jsonl.gz" \
 --protected-aliases "$pack/protected-aliases-1.json" --ordinary-aliases "$pack/exact-owner-archive-aliases.jsonl.gz" --model-aliases "$pack/reviewed-latin-model-aliases-1.json" --out "$stamp/rank"
python "$pack/plan_remaining_closeout.py" --index "$stamp/index.sqlite" --owner "$owner" --queue "$stamp/remaining.jsonl.gz" --rank "$stamp/rank" --base-role "$pack/es-criar-base-role.jsonl.gz" --out "$stamp/plan"
mv -T -- "$stamp" "$final"
trap - EXIT
