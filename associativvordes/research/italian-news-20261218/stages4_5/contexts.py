from mw import *
import re

pairs = set(
    "calcio pesca riso tasso miglio corso tema ora euro sito grado testo auto vite comune piano capitale penna lama fine sale".split()
)


def worker2(i):
    c = Counter()
    examples = {}
    for line in (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    ):
        id, doc = j.loads(line)
        for s in doc:
            x = [(w[1], w[2], a, w[0]) for a, b, ws in s for w in ws]
            for k, (l, t, a, w) in enumerate(x):
                if t != "NOUN" or l not in pairs:
                    continue
                for side in (-1, 1):
                    if 0 <= k + side < len(x):
                        other = x[k + side][3].lower()
                        if len(other) > 2 and other.isalpha():
                            key = (l, side, other)
                            c[key] += 1
                            if key not in examples:
                                examples[key] = (id, a)
    return c, examples


if __name__ == "__main__":
    total = Counter()
    ex = {}
    with mp.Pool(5) as pool:
        for c, e in pool.imap(worker2, range(len(items)), chunksize=12):
            total.update(c)
            for k, v in e.items():
                ex.setdefault(k, v)
    with open("collocations.tsv", "w") as f:
        print("lemma", "side", "neighbor", "n", "record", "offset", sep="\t", file=f)
        for k, n in total.most_common():
            print(*k, n, *ex[k], sep="\t", file=f)
