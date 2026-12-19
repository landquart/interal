import csv, json, re
from collections import Counter
from ipm import data, block, locked

locked()
den = Counter()
audit = Counter()
tags = Counter()
for l, t, w, a, b, c, state, reason, key in block("output/decisions"):
    tags[t] += a + b + c
    if t not in {"PUNCT", "SYM"}:
        for i, n in enumerate([a, b, c]):
            den[i] += n
assert sum(tags.values()) == 61628761
assert tags["PUNCT"] + tags["SYM"] == 6989862
den[3] = sum(den.values())
with open("denominators.tsv") as f:
    assert [int(r["N"]) for r in csv.DictReader(f, delimiter="\t")] == [
        den[i] for i in range(4)
    ]
dist = {
    (r["lemma"], r["upos"]): [int(r[k]) for k in "LIF"]
    for r in data("output/distribution.tsv")
    if int(r["kept"])
}
for r in data("finish/pos.tsv"):
    dist[r["lemma"], r["upos"]] = [int(r[k]) for k in "LIF"]
for r in data("finish/recovered.tsv"):
    if r["new"] == "primarie":
        dist["primarie", "NOUN"]["LIF".index(r["record"][0])] += 1
seen = set()
with open("italian.tsv", encoding="utf8") as f:
    for r, old in zip(
        csv.DictReader(f, delimiter="\t"), data("finish/italian.tsv"), strict=True
    ):
        l, t = r["lemma"], r["upos"]
        assert l not in seen and all(
            r[k] == old[k]
            for k in ["lemma", "upos", "pending_same_pos", "decision", "group"]
        )
        seen.add(l)
        ns = dist[l, t]
        for i, k in enumerate(["Leipzig", "IlPost", "Fanpage", "total"]):
            n = int(r[k + "_count"])
            v = r[k + "_ipm"]
            assert (
                n
                == (ns[i] if i < 3 else sum(ns))
                == int(old["LIF"[i] if i < 3 else "count"])
            )
            assert re.fullmatch(r"[0-9]+\.[0-9]{6}", v)
            q, rem = divmod(n * 10**12, den[i])
            assert int(v.replace(".", "")) == q + int(2 * rem >= den[i])
            audit[i] += n
assert len(seen) == 44685 and audit[3] == 45935190
print("OK", len(seen), "lemmas", len(seen) * 4, "rates", den, audit)
