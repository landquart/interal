#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
packet=$(mktemp)
trap 'rm -f "$packet"' EXIT
python - "$packet" <<'PY'
import base64,gzip,hashlib,sys
from pathlib import Path
raw=gzip.decompress(base64.b64decode(Path('stage643-historical-reuse-integrated-models.json.gz.b64.txt').read_text()))
assert hashlib.sha256(raw).hexdigest()=='b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc'
Path(sys.argv[1]).write_bytes(raw)
PY
bash replay_stage643_post_wave10.sh "$out" "$base" --reviewed-model-packet "$packet" "$@"
