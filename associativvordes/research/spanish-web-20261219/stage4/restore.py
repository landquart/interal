from pathlib import Path
import subprocess, hashlib

for row in open("sources.tsv"):
    digest, name, url = row.strip().split("\t")
    p = Path("../es3") / name
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        tmp = p.with_suffix(p.suffix + ".part")
        subprocess.run(
            ["curl", "-fLsS", "--retry", "3", "-o", str(tmp), url], check=True
        )
        if hashlib.file_digest(tmp.open("rb"), "sha256").hexdigest() != digest:
            raise ValueError(name)
        tmp.replace(p)
    if hashlib.file_digest(p.open("rb"), "sha256").hexdigest() != digest:
        raise ValueError(name)
