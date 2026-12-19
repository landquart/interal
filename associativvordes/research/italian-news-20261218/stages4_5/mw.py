from lex import *
from pathlib import Path
import multiprocessing as mp

root = Path("../fast3")
items = j.loads((root / "manifest.json").read_bytes())


def worker(i):
    a, b, *_ = items[i]
    with open("../result/corpus.jsonl", "rb") as f:
        f.seek(a)
        records = f.read(b - a).splitlines()
    data = (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    )
    c = Counter()
    for rec, line in zip(records, data, strict=True):
        r = j.loads(rec)
        id, doc = j.loads(line)
        assert id == r["id"]
        for s in doc:
            for a, b, ws in s:
                if len(ws) > 1:
                    c[(id[0], r["text"][a:b], *(tuple(w[:3]) for w in ws))] += 1
    return c


if __name__ == "__main__":
    total = Counter()
    with mp.Pool(7) as pool:
        for c in pool.imap(worker, range(len(items)), chunksize=12):
            total.update(c)
    with z.open("mw.jsonl.zst", "wb") as f:
        for k, n in total.most_common():
            f.write(j.dumps([n, *k]) + b"\n")
