from show import *
from lex import *
from pathlib import Path


def read(n):
    return csv.DictReader(open("finish/" + n + ".tsv"), delimiter="\t")


result = {r["lemma"]: r for r in read("italian")}
dec = {r["lemma"]: r for r in read("decisions")}
refused = {r["lemma"] for r in read("exceptions")}
assert set(dec) == set(cases) and not refused & result.keys()
assert set(result) | refused == {r["lemma"] for r in tsv("selected")} | set(cases)
transfer=Counter(x['record'][0] for x in read('recovered') if x['new']=='primarie')
for r in tsv("selected"):
    if r['lemma']=='primarie':
        for s in 'LIF':r[s]=str(int(r[s])+transfer[s])
        r['count']=str(int(r['count'])+sum(transfer.values()))
    assert all(result[r["lemma"]][k] == v for k, v in r.items())
dist = defaultdict(Counter)
for r in read("pos"):
    dist[r["lemma"]][r["upos"]] = int(r["reviewed"])
    assert sum(int(r[k]) for k in "LIF") == int(r["reviewed"])
for l, r in dec.items():
    n = max(dist[l].values())
    top = sorted(t for t, x in dist[l].items() if x == n and x)
    assert int(r["max_count"]) == n and r["leading_upos"] == "|".join(top)
    if l in result:
        assert top == [result[l]["upos"]] and n == int(result[l]["count"])
for r in result.values():
    assert int(r["count"]) == sum(int(r[k]) for k in "LIF")
assert all(
    l not in result for l in ["calcio", "pesca", "riso", "poma", "turbine", "tentenna"]
)
b = Counter()
for l, t, id, a, g, reason in rows("finish/homonyms"):
    b[l, g, reason] += 1
assert b == Counter(
    {
        (r["lemma"], r["group"], r["method"]): int(r["observations"])
        for r in read("branch_counts")
    }
)
assert sum(b.values()) == 1455536
assert sum(1 for r in rows("finish/retag")) == 154665
print("OK", len(result), len(refused), len(dec), sum(b.values()))
