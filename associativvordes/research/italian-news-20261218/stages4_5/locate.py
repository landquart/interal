from mw import *
import csv

out = Path("output")


def table(f):
    return csv.DictReader(open(out / (f + ".tsv")), delimiter="\t")


watch = {(r["lemma"], r["upos"]) for r in table("etymology")}
known = {
    (l, t, w): k
    for l, t, w, a, b, c, s, r, k in rows("output/decisions")
    if s == "ok" and (k, t) in watch
}
edits = {
    (id, a): new for id, a, b, old, new in list(rows("patch")) + list(rows("plural"))
}
art = {(l, t, w) for l, t, w, *_ in j.loads((out / "articulated.json").read_bytes())}


def get(i):
    result = []
    for line in (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    ):
        id, doc = j.loads(line)
        for s in doc:
            for a, b, ws in s:
                if (id, a) in edits:
                    ws = [edits[id, a]]
                for w, l, t, *_ in ws:
                    if (l, t, w) in art:
                        for x, y in [("con", "ADP"), ("il", "DET")]:
                            if (x, y) in watch:
                                result.append([x, y, id, a, b])
                    elif (l, t, w) in known:
                        result.append([known[l, t, w], t, id, a, b])
    return result


if __name__ == "__main__":
    seen = Counter()
    with mp.Pool(7) as pool, z.open(out / "locations.jsonl.zst", "wb") as f:
        for group in pool.imap(get, range(len(items)), chunksize=5):
            for r in group:
                f.write(j.dumps(r) + b"\n")
                seen[tuple(r[:2])] += 1
    expected = {
        (r["lemma"], r["upos"]): int(r["kept"])
        for r in table("distribution")
        if (r["lemma"], r["upos"]) in watch
    }
    assert seen == expected, (Counter(expected) - seen).most_common(10)
    print("OK", len(seen), sum(seen.values()))
