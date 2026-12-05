#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
out=$1; base=$2; shift 2
packetdir=$(mktemp -d)
trap 'rm -rf "$packetdir"' EXIT
python - "$packetdir" <<'PY'
import base64,gzip,hashlib,sys
from pathlib import Path
for name,pin in (
 ('stage643-historical-reuse-integrated-models.json','b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc'),
 ('stage643-historical-priority-integrated-models.json','1f5ba6eea1d6a13f34e4be01ebb107ad4e5092759ff308d5e1eac81fbabfe8bb'),
 ('stage643-historical-closeout-models.json','b72b6be36e6a0b3d298c99314c47670585750d61397859e134f813ba6cb77c50'),
 ('stage643-historical-frozen-source-models.json','eba9c8fe0c49d4da63b8cc4a8f3dae6d3eac6814c108b01ac9cab986b588b23c'),
 ('stage643-historical-directed-reviewed-models.json','0ce3a1e0fe59d4dab702e564c99ed643d5d33177abfb5fb787d9b86c00dd5bb0'),
 ('stage643-historical-explicit-parent-models.json','5f50b1bff14b99cb33f7bc020448828afa419ac76d8b4c983fb5119052d2ee66'),
 ('stage643-historical-pivot-reviewed-models.json','921fdc2b6ab9051f49a93f3b379a31a76b9e7a392339e865d52c975d7dd989ac'),
 ('stage643-historical-iterative-parent-models.json','5fc900fe9287c2140767f55eaede2d02c1c29946d556b6041e96a350763db5ba'),
 ('stage643-historical-direct-branch-models.json','1474a0d52de0f3cefca64629fd64a09bc273ef15b917dbe8e45a1c19ce709b0b'),
 ('stage643-historical-priority-reuse-models.json','2f7cf0e4f21eff5d22e7314805115ee765ae777391281003762efb92d97e27a1'),
 ('stage643-historical-reading-alignment-models.json','84d0fb3f311f440bb11ef9c204b64737a63fb3b7d8d9b0896ed9f4393b906b1d'),
 ('stage643-historical-contextual-priority-models.json','c53c82d0f963d690ba85709b24ebb56d9f7eaff919df4d5271341d83b2750e99'),
 ('stage643-historical-shared-prefix-models.json','dc2232c5dfe0247e606ca7486e32c50a535473f053450268343be0e2210c4e63'),
 ('stage643-historical-exact-route-reuse-models.json','839162bf9e6eb07919ceb84a26050180799f0c5b07013ee399941f80f63f1f08'),
 ('stage643-historical-recovered-witness-models.json','3571fadabc0d8101c1caa978ba93c036349ab7c409016705ba43fb06ab2250a7'),
 ('stage643-historical-expanded-pivot-models.json','5587303118606e8f3de3aa603d1baf6be5635b2e93658d4655f07276ee4bc9a1'),
 ('stage643-historical-cross-language-route-models.json','b71e7ec4e1fff7c8363f6cbbe4472ddaf0e17d87091c301af9f27f6c9b3d2766'),
 ('stage643-historical-independent-branch-models.json','4c6c6a695c9681fda83ad960752dc7825b0e07602db6f593e3a16e36e1d75b16'),
 ('stage643-historical-shared-branch-resolution-models.json','a690dbf9c878f4b90d0c3e6911bc8d88d689f35cfcfd05a3f239b858e5a73247'),
 ('stage643-historical-specific-branch-proof-models.json','d35e8e4d946af3ddc513e4788ac1e4a76249c72ceda02c98210574e23399b29e'),
 ('stage643-historical-direct-compound-proof-models.json','519f3cf1bec3c8caedd8e6572a73eb017c441addbe83b5075e040620b2f620fb'),
 ('stage643-historical-lexical-chain-proof-models.json','8b631eca9771c404b26c3725738951e29b6319e31be6873306cabe6aa9ebfcef'),
 ('stage643-historical-final-shared-route-models.json','9b7e629b51a70124bdf8c377d4a24a885805212de2da4859e769bf9131c9d81e'),
 ('stage643-historical-remaining-shared-proof-models.json','d4d4f698b05b6a8d2f5a18492974ca324600322687f513af859d22343d96efd9'),
 ('stage643-historical-direct-native-pivot-models.json','899c48b23cc3d0e233bbf04f9310afd955184d2a3b53137d3543b218287cf08e'),
 ('stage643-historical-source-adjudication-models.json','9d349f0158223156d96fe71ab39a363a60dc87828e06390897ee42b7190a255f'),
 ('stage643-historical-final-pivot-recheck-models.json','b6df7952a7536e2097c61504d6a77175e8213b03f9ed0cf6e99c0e25a67e286f')):
    raw=gzip.decompress(base64.b64decode(Path(name+'.gz.b64.txt').read_text()))
    assert hashlib.sha256(raw).hexdigest()==pin
    (Path(sys.argv[1])/name).write_bytes(raw)
PY
bash replay_stage643_post_wave10.sh "$out" "$base" --reviewed-model-packet "$packetdir/stage643-historical-reuse-integrated-models.json" --reviewed-model-packet "$packetdir/stage643-historical-priority-integrated-models.json" --reviewed-model-packet "$packetdir/stage643-historical-closeout-models.json" --reviewed-model-packet "$packetdir/stage643-historical-frozen-source-models.json" --reviewed-model-packet "$packetdir/stage643-historical-directed-reviewed-models.json" --reviewed-model-packet "$packetdir/stage643-historical-explicit-parent-models.json" --reviewed-model-packet "$packetdir/stage643-historical-pivot-reviewed-models.json" --reviewed-model-packet "$packetdir/stage643-historical-iterative-parent-models.json" --reviewed-model-packet "$packetdir/stage643-historical-direct-branch-models.json" --reviewed-model-packet "$packetdir/stage643-historical-priority-reuse-models.json" --reviewed-model-packet "$packetdir/stage643-historical-reading-alignment-models.json" --reviewed-model-packet "$packetdir/stage643-historical-contextual-priority-models.json" --reviewed-model-packet "$packetdir/stage643-historical-shared-prefix-models.json" --reviewed-model-packet "$packetdir/stage643-historical-exact-route-reuse-models.json" --reviewed-model-packet "$packetdir/stage643-historical-recovered-witness-models.json" --reviewed-model-packet "$packetdir/stage643-historical-expanded-pivot-models.json" --reviewed-model-packet "$packetdir/stage643-historical-cross-language-route-models.json" --reviewed-model-packet "$packetdir/stage643-historical-independent-branch-models.json" --reviewed-model-packet "$packetdir/stage643-historical-shared-branch-resolution-models.json" --reviewed-model-packet "$packetdir/stage643-historical-specific-branch-proof-models.json" --reviewed-model-packet "$packetdir/stage643-historical-direct-compound-proof-models.json" --reviewed-model-packet "$packetdir/stage643-historical-lexical-chain-proof-models.json" --reviewed-model-packet "$packetdir/stage643-historical-final-shared-route-models.json" --reviewed-model-packet "$packetdir/stage643-historical-remaining-shared-proof-models.json" --reviewed-model-packet "$packetdir/stage643-historical-direct-native-pivot-models.json" --reviewed-model-packet "$packetdir/stage643-historical-source-adjudication-models.json" --reviewed-model-packet "$packetdir/stage643-historical-final-pivot-recheck-models.json" "$@"
