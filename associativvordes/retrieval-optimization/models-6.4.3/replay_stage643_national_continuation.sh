#!/bin/bash
# Additive, locked national formation review packets. No production output.
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
packetdir=$(mktemp -d)
trap 'rm -rf "$packetdir"' EXIT
python - "$packetdir" <<'PY'
import base64,gzip,hashlib,sys
from pathlib import Path
for n,pin in (
 (1,'68e0ac84f8f7a3fcc50038bf48bca529b29808a7616edd2377676d6e0aa6678b'),
 (2,'051c64557d8d508509ad8e221c6064a8e86f2f7b60ecfd1960b0913f313d1bea'),
 (3,'93dff061241359a01ffad53ad6ea96b199e26aba9c55171b81bc9294e887118b'),
 (4,'afbac37457db432af556c74e8de5048047043c62797deb701c477fd25c434dd9'),
 (5,'8a862f38f5e5755cc0a01b4a110e4b264f0549484aee76a9f332573ebb0ff98f'),
 (6,'38f98b449bddb7d2eb8f3fbb87b4c3dd611b3ae8d82a78b708ab5f10859cab0c'),
 (7,'ad88a10eab7a2d566c229c7cea244f9d302e6921ef9151c80b0e6487b4ed53ab'),
 (8,'58fdc95a61407b5e864913b0c8d3a0c2b1ebcbfed4c803177af99d42d732473e'),
 (9,'e5529dc62104d1e355bb58885a40ad372de63ef15c914d265c79e84a4fb01015'),
 (10,'0b7a693c444f14da9166ad21ecfcf3e5f6fb89abe1eeed0c8b3e9d5583ce0bfb'),
 (11,'0d7720971536361050f0af5da01efec9b05c7b4c8ff584b8f1e05e6312ff9620'),
 (12,'e360c8f69102b95f3740ccef3f6cedfdba535f7e7974146ff5728a7b08eaf2a3'),
 (13,'954dd0ccee6330d1ad7a9d2770f1074b764729fa06a82a86a94ff485cc7f94cb'),
 (14,'3573087d034fc8ef79e1088f9cf57ab48c9c226d542dc63e3608c5184b055775'),
 (15,'88c209a1795d31aff4315ecd1a229bcfcfb951e1b8f7704729187b9752648099'),
 (16,'3706e557fa5d0f8fa3985c091c0f77b02d639838581ee5cef791f855a8e4e12f'),
 (17,'a0f4e2690cf7e283f9f3908061fee7b31eccdd60d45d1c11b07a9c1ce2f56be0'),
 (18,'98f3d702480f1cb467f62d5c1cd4e8f2dc1446f37d1ef56404890344cd9e7951'),
 (19,'019dafbe75efc8887c9f2d29637662aa649d5e10dd99c5c86cb63bb9e6184e79'),
 (20,'82282eb177bd7a451587bd4ab7676a896e797f496420d85545f1329b65185bd3')):
    name=f'stage643-national-ende-ru-round{n}-models.json'
    raw=gzip.decompress(base64.b64decode(Path(name+'.gz.b64.txt').read_text()))
    if hashlib.sha256(raw).hexdigest()!=pin: raise ValueError('national packet checksum drift')
    (Path(sys.argv[1])/name).write_bytes(raw)
PY
bash replay_stage643_national_ende_ru.sh "$out" "$base" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round1-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round2-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round3-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round4-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round5-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round6-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round7-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round8-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round9-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round10-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round11-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round12-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round13-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round14-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round15-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round16-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round17-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round18-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round19-models.json" \
 --reviewed-model-packet "$packetdir/stage643-national-ende-ru-round20-models.json" "$@"
