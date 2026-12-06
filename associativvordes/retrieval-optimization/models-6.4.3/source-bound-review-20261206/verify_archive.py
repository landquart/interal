"""Verify the separately distributed stage 6.4.3 checkpoint archive without extraction."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

def main(path):
    receipt = json.loads(Path(__file__).with_name("receipt.json").read_text())
    with open(path, "rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == receipt["archive"]["sha256"]
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        manifest = json.loads(z.read("SHA256SUMS.json"))
        assert set(z.namelist()) == set(manifest) | {"SHA256SUMS.json"}
        for name, digest in manifest.items():
            with z.open(name) as f:
                assert hashlib.file_digest(f, "sha256").hexdigest() == digest, name
        assert manifest["index.sqlite"] == receipt["index_sha256"]
        assert manifest["proof/reuse-review-2/model-audit.jsonl.gz"] == receipt["rank_sha256"]
        assert manifest["acceptance.json"] == receipt["acceptance_sha256"]
        assert manifest["code/rank_closeout_frequency.py"] == receipt["rank_code_sha256"]
        assert manifest["proof/nav-hold.json"] == receipt["nav_hold_sha256"]
        accept = json.loads(z.read("acceptance.json"))
        assert accept["stage_completed"] is False
        assert accept["counts"]["membership"] == 8162
        assert accept["counts"]["binding"] == 8151
        assert accept["ranks"]["full_scope_certified"] == 0
    print("Verified open checkpoint archive; not final acceptance.")

if __name__ == "__main__":
    main(sys.argv[1])
