from lex import *
from pathlib import Path
import csv


def tab(name):
    return csv.DictReader(open("output/" + name + ".tsv"), delimiter="\t")


log = j.loads(Path("output/audit.json").read_bytes())
counts = Counter()
tot = Counter()
leaders = defaultdict(list)
for l, t, w, a, b, c, s, r, k in rows("output/decisions"):
    assert min(a, b, c) >= 0
    tot[s] += a + b + c
    if s != "drop":
        for i, n in enumerate([a, b, c]):
            if n:
                counts[k, t, s, i] += n
assert [tot["ok"], tot["hold"], tot["drop"]] == [
    log["kept"],
    log["held"],
    log["dropped"],
]
assert sum(tot.values()) == log["after"]
assert (
    log["input"]
    - sum(len(x[3]) - 1 for x in rows("patch"))
    + sum(sum(x[3:]) for x in j.loads(Path("output/articulated.json").read_bytes()))
    == log["after"]
)
for r in tab("distribution"):
    l, t = r["lemma"], r["upos"]
    for s, p, f in [("ok", "", "kept"), ("hold", "pending_", "pending")]:
        vals = [int(r[p + x]) for x in "LIF"]
        assert sum(vals) == int(r[f])
        for i, v in enumerate(vals):
            assert v == counts.pop((l, t, s, i), 0)
    leaders[l].append((int(r["kept"]), t, int(r["pending"]), int(r["etym_groups"])))
assert not counts
seen = set()
for r in tab("selected"):
    l, t, n = r["lemma"], r["upos"], int(r["count"])
    assert l not in seen and n == sum(int(r[x]) for x in "LIF") and n > 0
    assert all((n == a and e < 2) if u == t else n > a + b for a, u, b, e in leaders[l])
    seen.add(l)
assert {"calcio", "pesca", "riso", "cossemél", "contago", "selfia"}.isdisjoint(seen)
assert {"legge", "lavoro", "ancora", "streaming", "film", "porta"} <= seen
other = {x["lemma"] for x in tab("unresolved")}
assert not seen & other and seen | other == set(leaders)
refs = list(csv.DictReader(open("examples.tsv"), delimiter="\t"))
needed = {(r["lemma"], r["upos"], r["record"], int(r["offset"])) for r in refs}
for l, t, id, a, b in rows("output/locations"):
    needed.discard((l, t, id, a))
assert not needed, needed
keys = {r["sense_id"] for r in refs}
for line in open("it.jsonl", "rb"):
    if b'"pos": "noun"' in line:
        for s in j.loads(line)["senses"]:
            keys.discard(s.get("id"))
assert not keys, keys
print("OK", tot, len(seen), len(other), len(refs))
