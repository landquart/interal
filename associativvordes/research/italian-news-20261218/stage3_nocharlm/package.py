import zipfile
from verify import *
from pathlib import Path

if __name__ == "__main__":
    partial = "--partial" in sys.argv
    report = verify(not partial)
    rows = j.loads(Path("verified.json").read_bytes())
    name = "Interal_Italian_Stage3" + ("_checkpoint" if partial else "") + ".zip"
    tmp = Path("../" + name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as f:
        for path in [
            "manifest.json",
            "progress.json",
            "coverage.json",
            "verified.json",
            "process.py",
            "verify.py",
            "package.py",
            "run.sh",
            "monitor.sh",
            "README.md",
            "requirements.txt",
            "tests.py",
        ]:
            f.write(path, "stage3_nocharlm/" + path)
        for path in ["fetch.py", "sources.tsv"]:
            f.write("../bench/" + path, "bench/" + path)
        f.write("stage1-sources.md", "stage3_nocharlm/stage1-sources.md")
        for i, h in rows:
            p, q = paths(i)
            assert sha(p) == h
            f.write(p, "stage3_nocharlm/" + str(p), compress_type=zipfile.ZIP_STORED)
            f.write(q, "stage3_nocharlm/" + str(q))
    with zipfile.ZipFile(tmp) as f:
        assert f.testzip() is None
    tmp.replace("../" + name)
    print(name, sha("../" + name))
