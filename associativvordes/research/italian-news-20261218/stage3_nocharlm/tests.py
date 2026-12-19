from verify import *
from tempfile import TemporaryDirectory
from unittest.mock import patch
import process


def test_split():
    for t in ["a\nb", ("Il tempo. " * 1400), "un " + ("nome " * 3000), "«Roma?»"]:
        out = list(split(t))
        assert all(t[a : a + len(s)] == s for a, s in out)
        assert "".join("".join(s.split()) for a, s in out) == "".join(t.split())


def test_meta():
    manifest = j.loads(Path("manifest.json").read_bytes())
    assert len(manifest) == 4849
    assert manifest[0][0] == 0 and manifest[-1][1] == source.stat().st_size
    assert all(a[1] == b[0] for a, b in zip(manifest, manifest[1:]))
    assert sum(s[2] for s in manifest) == 1114756
    assert sum(s[3] for s in manifest) == 49022473
    for i in [0, len(manifest) // 2, len(manifest) - 1]:
        rows = records(manifest[i])
        assert sum(len(b) for b in batches(rows)) == sum(
            len(list(split(r["text"]))) for r in rows
        )


def test_corrupt():
    spec = j.loads(Path("manifest.json").read_bytes())[0]
    m = inspect(0, spec)
    assert not m["flags"] and m["count"]["input_words"] == 10003
    with TemporaryDirectory() as d:
        p, q = paths(0)
        foreign = Path(d) / 'foreign.json'
        meta = j.loads(q.read_bytes())
        meta['model'] = 'combined_charlm'
        foreign.write_bytes(j.dumps(meta))
        with patch("verify.paths", return_value=(p, foreign)):
            try:
                inspect(0, spec)
            except AssertionError:
                pass
            else:
                raise ValueError("foreign model accepted")
        bad = Path(d) / "bad"
        bad.write_bytes(p.read_bytes()[:-1])
        with patch("verify.paths", return_value=(bad, q)):
            try:
                inspect(0, spec)
            except AssertionError:
                pass
            else:
                raise ValueError("truncated data accepted")


if __name__ == "__main__":
    test_split()
    test_meta()
    test_corrupt()
    print("OK")
