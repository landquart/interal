from process import *
import itertools
from collections import Counter
import unicodedata as u


def inspect(i, spec):
    p, q = paths(i)
    m = j.loads(q.read_bytes())
    assert m.get("model") == MODEL
    assert m["i"] == i and m["spec"] == spec and sha(p) == m["sha256"]
    rows = records(spec)
    parsed = z.ZstdDecompressor().decompress(p.read_bytes()).splitlines()
    count = Counter()
    pos = Counter()
    src = {}
    flags = []
    for row, line in zip(rows, parsed, strict=True):
        ident, ss = j.loads(line)
        text = row["text"]
        assert ident == row["id"] and ss
        last = 0
        c = Counter(records=1, input_words=row["words"], sentences=len(ss))
        for sentence in ss:
            assert sentence
            for a, b, ws in sentence:
                assert last <= a < b <= len(text) and ws
                if text[last:a].strip():
                    flags.append([ident, last, a, "gap"])
                last = b
                c["tokens"] += 1
                if len(ws) > 1:
                    c["multiword"] += 1
                elif text[a:b] != ws[0][0]:
                    c["surface_change"] += 1
                for form, lemma, tag, feats in ws:
                    assert form and lemma and tag
                    if lemma == "_" or tag in ("X", "_"):
                        c["unknown"] += 1
                    if tag not in ("PUNCT", "SYM"):
                        c["nonpunct"] += 1
                    c["words"] += 1
                    pos[tag] += 1
        if text[last:].strip():
            flags.append([ident, last, len(text), "tail"])
        src.setdefault(ident[0], Counter()).update(c)
        count.update(c)
    assert (
        pos == m["pos"]
        and count["sentences"] == m["sentences"]
        and count["words"] == m["words"]
    )
    return dict(i=i, sha256=m["sha256"], count=count, pos=pos, sources=src, flags=flags)


def verify(require=True):
    items = j.loads(Path("manifest.json").read_bytes())
    pending = []
    stats = Counter()
    pos = Counter()
    src = {}
    flags = []
    verified = []
    Path("checked").mkdir(exist_ok=True)
    for i, spec in enumerate(items):
        p, q = paths(i)
        if not q.exists():
            pending.append(i)
            continue
        assert j.loads(q.read_bytes()).get("model")==MODEL
        cache = Path(f"checked/{i:05d}.json")
        if (
            not cache.exists()
            or (d := j.loads(cache.read_bytes()))["sha256"] != sha(p)
            or d["sha256"] != j.loads(q.read_bytes())["sha256"]
        ):
            d = inspect(i, spec)
            save(cache, j.dumps(d))
        stats.update(d["count"])
        pos.update(d["pos"])
        flags.extend(d["flags"])
        verified.append([i, d["sha256"]])
        for k, c in d["sources"].items():
            src.setdefault(k, Counter()).update(c)
    report = dict(
        model=MODEL,
        verified=len(verified),
        parts=len(items),
        pending=len(pending),
        stats=stats,
        sources=src,
        pos=pos,
        uncovered=len(flags),
        corpus_sha256=digest,
    )
    print(report, flush=True)
    save(Path("coverage.json"), j.dumps(flags))
    save(Path("verified.json"), j.dumps(verified))
    save(
        Path("progress.json"), j.dumps(report, option=j.OPT_INDENT_2 | j.OPT_SORT_KEYS)
    )
    if require:
        assert (
            not pending
            and stats["input_words"] == 49022473
            and stats["records"] == 1114756
        )
        assert sha(source) == digest and not flags
        assert {k: v["input_words"] for k, v in src.items()} == dict(
            L=19245957, I=6055937, F=23720579
        )
    return report


if __name__ == "__main__":
    verify("--partial" not in sys.argv)
