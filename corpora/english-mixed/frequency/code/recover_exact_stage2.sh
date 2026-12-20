#!/usr/bin/env bash
# Recover only exact previously admitted source packets; never substitute unverified network snapshots.
set -euo pipefail
P="$1";B="$2";R="$B/recovery";ST="$R/stage1-code"
export PYTHONPATH="$B/toolkit/vendor:$P/state/code" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$ST" "$R/release" "$R/support-full" "$P/state/final-shards" "$P/state"
unzip -o -q "$P/Interal_EN_Mixed_1.0_materials.zip" "pipeline/*" "source-manifest.json" "qa/statistics.json" "oanc_hansard/OANC-license.txt" -d "$ST"
cp "$ST/qa/statistics.json" "$R/release/statistics.json"
if [ ! -e "$R/release/Interal_EN_Mixed_1.0.jsonl.zst" ]; then
 ln -s "$P/Interal_EN_Mixed_1.0.jsonl.zst" "$R/release/Interal_EN_Mixed_1.0.jsonl.zst"
fi
declare -A prepped
mapfile -t todo < <(python -c 'import json,sys; print("\n".join(d["path"] for d in json.load(open(sys.argv[1]))["files"]))' "$ST/source-manifest.json")
while :; do
 if [ -f "$R/blogs/blogs-candidates.jsonl.zst" ] && [ ! -e "$R/blogs/blogs-origin.jsonl.zst" ]; then
  got=$(sha256sum "$R/blogs/blogs-candidates.jsonl.zst" | cut -d' ' -f1)
  if [[ "$got" == d862f1423bf2fea0d6b9c3f30e95a8d08be00858bbd2ca4e43ff8a28ffa20059 ]]; then
   python "$ST/pipeline/blog_origins.py" "$R/blogs/blogs-candidates.jsonl.zst" "$R/blogs/blogs-origin.jsonl.zst.tmp"
   mv "$R/blogs/blogs-origin.jsonl.zst.tmp" "$R/blogs/blogs-origin.jsonl.zst"
  fi
 fi
 missing=()
 for f in "${todo[@]}"; do if [ ! -f "$R/$f" ]; then missing+=("$f"); fi; done
 if [ "${#missing[@]}" -eq 0 ]; then break; fi
 printf 'Computing stage2 in parallel; waiting for %s packets: %s\n' "${#missing[@]}" "${missing[*]}"
 sleep 20
done
cmp "$ST/oanc_hansard/OANC-license.txt" "$R/oanc_hansard/OANC-license.txt"
if [[ ! -f "$R/support-full/replay-receipt.json" ]]; then
 python "$ST/pipeline/build.py" ingest --base "$R" --manifest "$ST/source-manifest.json" --db "$R/stage1.sqlite"
 python "$ST/pipeline/freeze.py" freeze --base "$R" --db "$R/stage1.sqlite" --release "$R/release" --out "$R/support-full"
fi
python "$P/state/code/clean_stage2.py" --corpus "$P/Interal_EN_Mixed_1.0.jsonl.zst" --reserve "$R/support-full/Interal_EN_Mixed_1.0.replay-surplus.jsonl.zst" --receipt "$R/support-full/replay-receipt.json" --db "$R/stage2.sqlite" --out "$P/state/final-shards"
python - "$P/evidence/clean-manifest.json" "$P/state/final-shards/clean-manifest.json" <<'PY'
import hashlib,json,sys
from pathlib import Path
x,y=map(Path,sys.argv[1:]);a,b=[json.loads(p.read_bytes()) for p in (x,y)]
if a!=b:
 print('Stage 2 restoration differing keys',[(k,'differs') for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)])
 print('Changed former shard hashes',sum(p!=q for p,q in zip(a['blocks'],b['blocks'],strict=True)))
 raise SystemExit(3)
print(json.dumps({'exact_stage2_manifest_recovered':True,'sha256':hashlib.file_digest(y.open('rb'),'sha256').hexdigest(),'blocks':len(b['blocks']),'words':sum(z['preliminary_words'] for z in b['blocks'])}))
PY
