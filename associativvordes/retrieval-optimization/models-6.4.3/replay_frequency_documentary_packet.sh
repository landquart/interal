#!/usr/bin/env bash
# Read original source strata without changing the current experimental model.
set -euo pipefail
cd "$(dirname "$0")"
packet="${1:?usage: $0 signed-documentary-packet}"
readarray -t languages < <(python - "$packet" <<'PY'
import gzip,json,sys
from pathlib import Path
from verified_frequency_packet import verify
p=verify(Path("."),sys.argv[1])
with gzip.open(p+".jsonl.gz","rt") as h:
    print("\n".join(sorted({json.loads(l)["language"] for l in h})))
PY
)
if [[ "${#languages[@]}" == 0 ]]; then exit 1; fi
entries=" ${languages[*]} "
R=../interal641/repo/associativvordes
BASE=../interal641/snapshot/base.sqlite
ED=../interal641/kaikki
a=()
if [[ "$entries" == *" fr "* ]]; then
  python bind_tlfi_full_French_original_lexeme_counts.py --work . --base "$BASE" --repo "$R" --native "$ED/fr.gz" --documentary-packet "$packet" & a+=("$!")
fi
if [[ "$entries" == *" de "* || "$entries" == *" es "* ]]; then
  python bind_remaining_three_language_typed_frontier.py --work . --base "$BASE" --repo "$R" --ed "$ED" --cache "${INTERAL643_DUDEN_NOUN_CACHE:-/tmp/interal643-frontier58-duden}" --documentary-packet "$packet" & a+=("$!")
fi
if [[ "$entries" == *" it "* ]]; then
  python bind_italian_treccani_corpus_lanes.py --work . --base "$BASE" --repo "$R" --morph it-morph/official.tgz --mod "$ED/it.gz" --native ../review-inputs/stage641-native-sources/it-native.gz --documentary-packet "$packet" & a+=("$!")
fi
if [[ "$entries" == *" ru "* ]]; then
  python bind_russian_vasmer_frequency_lanes.py --work . --base "$BASE" --repo "$R" --native "$ED/ru.gz" --documentary-packet "$packet" & a+=("$!")
fi
if [[ "$entries" == *" en "* ]]; then
  python bind_bnc_document_verified_per_word_strata.py --work . --base "$BASE" --repo "$R" --raw raw-bnc/bnc-clean2.tsv --old raw-bnc/bnc-doc.num.xz --xml raw-bnc/BNC-XML-2554.zip --wheel raw-bnc/spacy/spacy_lookups_data-1.0.5-py2.py3-none-any.whl --native "$ED/en.gz" --supplement-disjoint --documentary-packet "$packet" & a+=("$!")
fi
rc=0
for pid in "${a[@]}"; do wait "$pid" || rc=1; done
exit "$rc"
