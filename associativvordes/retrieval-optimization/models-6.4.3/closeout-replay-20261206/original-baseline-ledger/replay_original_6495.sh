#!/bin/bash
set -euo pipefail
test "$#" -eq 5 || { echo "usage: $0 PROGRAM_DIR WORK_DIR EVIDENCE_DIR FRESH_OUT_DIR ANCHOR_CACHE_GENERATOR" >&2; exit 1; }
P="$(realpath "$1")"
R="$(realpath "$2")"
D="$(realpath "$3")"
O="$(realpath "$4")"
C="$(realpath "$5")"
base="$R/Interal_6.4_owner_batch_applied/effective-index.sqlite"
freq="$R/Interal_643_automatic_frequency/result/frequency.sqlite"
ipm="$R/Interal_643_IPM_integrated/result/index-with-ipm.sqlite"
p=/usr/bin/python3
mkdir -p "$O"
"$p" "$P/propagate_confirmed_suffix_models.py" --index "$ipm" --base "$base" --source "$D/source" --frequency "$freq" --work "$P" --auto "$R/Interal_643_automatic_frequency" --out "$O/result313"
"$p" "$C" "$D" "$P" "$O" > "$O/route-cache.log"
"$p" "$P/build_graph.py" --index "$O/result313/index.sqlite" --queue "$O/result313/remaining-model-scopes.jsonl.gz" --cache "$O/article-cache.jsonl.gz" --archive "$D/gh-15334035661.zip" --base "$base" --source "$D/source" --work "$P" --out "$O/graph313"
replay() {
  "$p" "$P/$1" --index "$O/$2/index.sqlite" --base "$base" --frequency "$freq" --work "$P" --delta "$3" --queue "$O/$2/remaining-model-scopes.jsonl.gz" --out "$O/$4"
}
replay apply_graph_delta.py result313 "$O/graph313/graph-delta.jsonl.gz" result2-313
base64 -d "$P/reviewed-anchor-delta1.jsonl.gz.b64.txt" > "$O/route1.gz"
base64 -d "$P/reviewed-anchor-delta2.jsonl.gz.b64.txt" > "$O/route2.gz"
replay apply_route_delta.py result2-313 "$O/route1.gz" anchor1
replay apply_second_delta.py anchor1 "$O/route2.gz" anchor2
replay apply_batch_delta.py anchor2 "$P/mass-documentary-delta.jsonl.gz" mass
replay apply_owner_review.py mass "$P/owner-model-review.jsonl.gz" owner6495
(
  cd "$O"
  sha256sum -c <<'CHECKSUM'
2cccdc949217e191ceddb5436c3f370a3596d1bdb5967f31a2ae668d5ca76390  result313/exact-suffix-delta.jsonl.gz
903025ad6c4126663c007487b19ebbb0ee242d9d063d3c33c1a634f9f9982a5b  article-cache.jsonl.gz
c793762c4d62151da9e86a107db7269c55fa76c538fc4928a86839177d7a704d  graph313/graph-delta.jsonl.gz
62f7a6dbe9de09b10295bff4c98e184667637bec8a6d3f699c0c62ba8aad4adf  result2-313/graph-delta.jsonl.gz
2a7f0d568a234b7088e7cbb91416d7bdbc6dd5f70a11c3669bcb7288633cc1e6  result2-313/index.sqlite
aa3e56048259a679c525a14248d2a84f4aa907562e1f3b998147f8baf885adeb  anchor1/index.sqlite
b9e94d47f444c48204da2bb7da03f613e482d1f76d888f59d4c2cb639c02f29b  anchor2/index.sqlite
5bc6a786b0e88cc0c239f9a58ca6629c7e423a19d46fe403e89c6d9def4da5c1  mass/index.sqlite
d1ed30d8945b064d2f6ce25c4de66bb0a7ab4f3c9294877fdfb6d64fd994bbaf  owner6495/index.sqlite
CHECKSUM
)
