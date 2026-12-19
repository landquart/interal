import orjson as j, zstandard as z, hashlib, multiprocessing as mp, sys
from pathlib import Path
from collections import Counter

root = Path(sys.argv[1] if len(sys.argv) > 1 else "../fast3")
read = (root / "verified.json").read_bytes()
assert (
    hashlib.sha256(read).hexdigest()
    == "2f1c43408b38fc916ad9794182ff77f2c7a0ff926a1307ea0602301026576676"
)
parts = j.loads(read)


def worker(group):
    freq = {}
    counts = Counter()
    for i, h in group:
        p = root / "parts" / f"{i:05d}"
        raw = p.with_suffix(".zst").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == h
        assert (
            j.loads(p.with_suffix(".json").read_bytes())["model"]
            == "stanza-1.10.1-it-pos-lemma-combined_nocharlm"
        )
        for line in z.ZstdDecompressor().decompress(raw).splitlines():
            id, doc = j.loads(line)
            src = "LIF".index(id[0])
            for sent in doc:
                for a, b, ws in sent:
                    for w, l, t, _ in ws:
                        counts[t] += 1
                        k = (l, t, w)
                        r = freq.get(k)
                        if r is None:
                            freq[k] = r = [0, 0, 0, 0, id, a]
                        r[src] += 1
                        if a > sent[0][0] and w[:1].islower():
                            r[3] += 1
    return freq, counts


if __name__ == "__main__":
    allf = {}
    tot = Counter()
    with mp.Pool(6) as pool:
        for i, (freq, c) in enumerate(
            pool.imap(worker, [parts[i : i + 100] for i in range(0, len(parts), 100)])
        ):
            tot.update(c)
            for k, r in freq.items():
                if k not in allf:
                    allf[k] = r
                else:
                    a = allf[k]
                    for n in range(4):
                        a[n] += r[n]
            print(i, len(allf), flush=True)
    assert (
        tot == j.loads((root / "progress.json").read_bytes())["pos"]
        and sum(tot.values()) == 61658935
    )
    with z.open("raw.jsonl.zst", "wb") as f:
        for k, r in sorted(allf.items()):
            f.write(j.dumps([*k, *r]) + b"\n")
