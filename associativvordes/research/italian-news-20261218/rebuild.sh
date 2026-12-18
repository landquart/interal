#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d "$PWD/rebuild.XXXXXX")
mkdir "$work/input"
download() {
    curl -fsSL --retry 3 "$1" -o "$work/input/$2"
}
download 'https://repo.data.saw-leipzig.de/resources?identifier=lcc/corpora/11022000000002429A/conllu' itnew.zst
for name in fanpage ilpost; do
    case "$name" in
      fanpage) rev=85a9f48851dbc52f1c7aa27c4376ab69d27e15b8 ;;
      ilpost) rev=dd0911ca646cbb4b6661796b9ec5f7aeabaf2aad ;;
    esac
    for part in test train val; do
        download "https://huggingface.co/datasets/ARTeLab/$name/resolve/$rev/$part.csv" "$name-$part.csv"
    done
done
(cd "$work/input" && sha256sum -c ../../inputs.sha256)
python3 merge.py "$work/input" "$work/data"
python3 check.py "$work/data"
python3 verify.py "$work/data"
(cd "$work/data" && sha256sum -c ../../outputs.sha256)
echo "$work/data"
