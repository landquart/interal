#!/usr/bin/env bash
# Place this script with build_open_news.py, build_wiki_news.py and WIKI_NEWS_INPUT_SHA256.txt.
set -euo pipefail
out="${1:-wiki_news}"
scripts="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out"
cd "$out"
fetch() {
  local name="$1" url="$2"
  local expected
  expected="$(awk -v name="$name" '$2 == name {print $1}' "$scripts/WIKI_NEWS_INPUT_SHA256.txt")"
  test -n "$expected"
  if [[ -f "$name" ]] && echo "$expected  $name" | sha256sum -c --status; then return; fi
  curl -fsSL --retry 2 -A 'InteralCorpus/1.0 (https://github.com/landquart/interal; stage1)' "$url" -o "$name.part"
  echo "$expected  $name.part" | sha256sum -c
  mv "$name.part" "$name"
}
wiki=https://huggingface.co/datasets/wikimedia/wikipedia/resolve/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/20231101.en
pile=https://huggingface.co/datasets/common-pile/news/resolve/13e76bdc8d49ed14d710fac7e3b61186cf74c8d3/v0/documents
for s in 04 17 31; do fetch "enwiki-$s.parquet" "$wiki/train-000$s-of-00041.parquet"; done
fetch enwikinews-20261201.xml.bz2 https://dumps.wikimedia.org/enwikinews/20261201/enwikinews-20261201-pages-articles.xml.bz2
for s in 360info globalvoices balkandiskurs oxpeckers; do fetch "$s.jsonl.gz" "$pile/00000_$s.jsonl.gz"; done
fetch eng_voanews.tgz https://github.com/bltlab/mot/releases/download/v1.11/eng_voanews.tgz
python "$scripts/build_wiki_news.py" wiki wikipedia.candidates.jsonl.zst enwiki-04.parquet enwiki-17.parquet enwiki-31.parquet --target 5650000
python "$scripts/build_wiki_news.py" wikinews wikinews.candidates.jsonl.zst enwikinews-20261201.xml.bz2 --target 11000000
for s in 360info globalvoices balkandiskurs oxpeckers; do python "$scripts/build_open_news.py" "$s" "$s.jsonl.gz" "$s.candidates.jsonl.zst" --target 4000000; done
python "$scripts/build_open_news.py" voa eng_voanews.tgz voa.candidates.jsonl.zst --target 4000000
zstd -qt ./*.candidates.jsonl.zst
