from mw import *

options = defaultdict(set)
with tarfile.open("../bench/data/morph.tgz") as f:
    for x in f.extractfile("current_version/morph-it_048.txt"):
        if b"NOUN-F:p" in x:
            w, l, t = x.decode("latin1").strip().split("\t")
            if l.endswith("a") and w == l[:-1] + "e":
                options[w].add(l)


def scan(i):
    out = []
    for row in (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    ):
        id, doc = j.loads(row)
        for s in doc:
            for k, (a, b, ws) in enumerate(s):
                if len(ws) != 1:
                    continue
                w, l, t, f = ws[0]
                if (
                    t != "NOUN"
                    or w.lower() != l
                    or l not in options
                    or len(options[l]) != 1
                    or l
                    in {
                        "grazie",
                        "ferie",
                        "esequie",
                        "nozze",
                        "spoglie",
                        "tenebre",
                        "mura",
                        "redini",
                        "stoviglie",
                        "forbici",
                    }
                ):
                    continue
                prev = s[k - 1][2][-1] if k else [""]
                agrees = (
                    prev[0].lower()
                    in {
                        "le",
                        "quelle",
                        "queste",
                        "alcune",
                        "molte",
                        "tutte",
                        "altre",
                        "diverse",
                        "sue",
                        "loro",
                    }
                    and prev[2] in ("DET", "ADJ")
                    and prev[0].lower() != "loro"
                )
                if agrees and "Number=Plur" in (f or "") and "Gender=Fem" in f:
                    out.append([id, a, b, [ws[0][:3]], [w, next(iter(options[l])), t]])
    return out


if __name__ == "__main__":
    with mp.Pool(6) as pool, z.open("plural.jsonl.zst", "wb") as f:
        for group in pool.imap(scan, range(len(items)), chunksize=12):
            for r in group:
                f.write(j.dumps(r) + b"\n")
