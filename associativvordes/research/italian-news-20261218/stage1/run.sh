#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.UTF-8
here="$(cd "$(dirname "$0")" && pwd)"
src="$1"
work="$2"
out="$3"
mkdir -p "$work" "$out"
if ! test -s "$work/lid.176.bin";then
 curl --fail --retry 3 -L https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin -o "$work/lid.176.bin.tmp"
 mv "$work/lid.176.bin.tmp" "$work/lid.176.bin"
fi
g++ -std=c++17 -O3 "$here/repeats.cpp" -o "$work/repeats.bin"
python3 "$here/prep.py" "$src" "$work"
python3 "$here/tests.py" "$src" "$work"
cat "$work"/p???.words | "$work/repeats.bin" > "$work/repeats"
python3 "$here/finish.py" "$src" "$work" "$out"
python3 "$here/verify.py" "$src" "$out"
python3 "$here/review.py" "$src" "$work" "$out"
python3 "$here/check_export.py" "$src" "$out"
(cd "$out" && sha256sum corpus.jsonl clean.txt report.json audit.jsonl review.jsonl review.tsv > results.sha256)
if test -f "$here/results.sha256";then (cd "$out" && sha256sum -c "$here/results.sha256");fi
