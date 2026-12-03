#!/usr/bin/env bash
# Restore the private, reproducible read-only evidence overlay from committed
# 6.4.1/6.4.2 builders and already-present frozen source files. Never publishes
# the overlay, the full ledger, library material, or independent review labels.
set -euo pipefail
if [[ $# != 5 ]]; then
    echo "Usage: bash $0 exact-git-repo exact-commit workspace stage641-input-dir original-source-dir" >&2
    exit 2
fi
git_repo=$(realpath "$1")
commit=$2
workspace=$(realpath "$3")
inputs=$(realpath "$4")
original=$(realpath "$5")
[[ "$commit" =~ ^[0-9a-f]{40}$ ]]
git -C "$git_repo" cat-file -e "$commit^{commit}"
required_base=dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1
required_overlay=5bcc6d936a5df2be9191e8d37569d32d10b9fd9ca25b04d43e4ecf31ea8c58a5
echo "$required_base  $inputs/base.sqlite" | sha256sum --check --status
base="$workspace/interal642"
dest="$base/experimental-evidence.sqlite"
mkdir -p "$base"
if [[ -f "$dest" ]]; then
    echo "$required_overlay  $dest" | sha256sum --check
    exit 0
fi
tmp=$(mktemp -d "$base/.restore-frozen-XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
prefix=associativvordes/retrieval-optimization
for component in evidence-6.4.2 diagnostic-6.4.1 chain-model-6.4; do
    mkdir "$tmp/$component"
    git -C "$git_repo" archive "$commit:$prefix/$component" | tar -xf - -C "$tmp/$component"
done
w="$tmp/evidence-6.4.2"
for file in native-open-readings-220.jsonl.gz productive-native-proposals-1322.jsonl.gz \
            prior-authority-and-review-654.jsonl.gz intake/scoped-owner-decisions.jsonl.gz intake/intake-receipt.json; do
    if [[ ! -f "$w/$file" ]]; then
        mkdir -p "$(dirname "$w/$file")"
        cp -p "$base/$file" "$w/$file"
    fi
done
mkdir "$tmp/library"
for file in 'Interal_180_etap02_final подправлено.docx' Interal_6.4.1_exact_and_derivative_routes.zip \
            Interal_6.4.1_full_source_replay.zip Interal_6.4.1_redo567_verified.zip; do
    source="$original/$file"
    [[ -f "$source" ]] || source="$workspace/$file"
    [[ -f "$source" ]]
    ln -s "$source" "$tmp/library/$file"
done
PYTHONPATH="$tmp/chain-model-6.4" python "$w/build_experimental_evidence.py" \
    --work "$w" --diagnostic "$tmp/diagnostic-6.4.1" --inputs "$inputs" \
    --library "$tmp/library" --out "$tmp/experimental-evidence.sqlite"
echo "$required_overlay  $tmp/experimental-evidence.sqlite" | sha256sum --check --status
if [[ ! -f "$base/six-edition-head-reopening-receipt.json" ]]; then
    cp -pn "$w/six-edition-head-reopening-receipt.json" "$base/"
fi
# The tmp directory shares a filesystem with the destination; hard linking
# completes atomically and refuses a concurrent replacement.
ln "$tmp/experimental-evidence.sqlite" "$dest"
echo "$required_overlay  $dest" | sha256sum --check
