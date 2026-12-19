from gather import *


def genders(i):
    out = []
    for line in (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    ):
        id, doc = j.loads(line)
        for s in doc:
            for a, b, ws in s:
                for w, l, t, f in ws:
                    if t == "NOUN" and (l, t, w) in lookup and (id, a) not in edits:
                        k, state, r = lookup[l, t, w]
                        if state == "ok" and targets[k] == "etymology" and f:
                            if "Gender=Masc" in f:
                                out.append([k, id, a, "m"])
                            if "Gender=Fem" in f:
                                out.append([k, id, a, "f"])
    return out


if __name__ == "__main__":
    with mp.Pool(4) as pool, z.open("gender.jsonl.zst", "wb") as f:
        for group in pool.imap(genders, range(len(items)), chunksize=8):
            for r in group:
                f.write(j.dumps(r) + b"\n")
