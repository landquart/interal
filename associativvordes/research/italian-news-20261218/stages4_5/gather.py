from locate import *

targets = {
    r["lemma"]: r["reason"]
    for r in table("unresolved")
    if r["reason"] != "pending_only"
}
lookup = {
    (l, t, w): (k, s, r)
    for l, t, w, a, b, c, s, r, k in rows("output/decisions")
    if k in targets and s != "drop"
}


def collect(i):
    p = []
    e = []
    for line in (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    ):
        id, doc = j.loads(line)
        for s in doc:
            x = []
            todo = []
            for a, b, ws in s:
                if (id, a) in edits:
                    ws = [edits[id, a]]
                for w, l, t, *_ in ws:
                    if (l, t, w) in art:
                        x.extend(["con", "il"])
                        continue
                    value = lookup.get((l, t, w))
                    if value:
                        k, state, r = value
                        todo.append([k, t, state, r, id, a, len(x)])
                    x.append(w)
            for entry in todo:
                k, t, state, r, ident, start, h = entry
                if targets[k] == "etymology":
                    e.append([*entry[:6], x[max(0, h - 4) : h], x[h], x[h + 1 : h + 5]])
                else:
                    p.append([*entry, x])
    return p, e


if __name__ == "__main__":
    with mp.Pool(7) as pool, z.open("posctx.zst", "wb") as f, z.open(
        "homctx.zst", "wb"
    ) as g:
        for p, e in pool.imap(collect, range(len(items)), chunksize=4):
            for r in p:
                f.write(j.dumps(r) + b"\n")
            for r in e:
                g.write(j.dumps(r) + b"\n")
