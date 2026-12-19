import csv, json, collections


def table(k):
    return list(csv.DictReader(open(k + ".tsv"), delimiter="\t"))


metrics = table("metrics")
domain = table("domain")
assert collections.Counter(x["id"][0] for x in domain) == dict(L=15, I=15, F=15)
assert len({x["id"] for x in domain}) == 45
assert len(table("summary")) == 5
for r in table("summary"):
    m = r["model"]
    docs = [x for x in metrics if x["model"] == m]
    for d, N in [("ISDT", 482), ("VIT", 1067)]:
        assert len(json.load(open(f"out/{m}.{d}.json"))["pred"]) == N
        group = {x["group"]: x for x in docs if x["test"] == d}
        for k in ["n", "aligned", "lemma", "upos", "both"]:
            assert sum(int(group[t][k]) for t in ["NOUN", "ADJ", "VERB", "ADV"]) == int(
                group["lex"][k]
            )
    for x in docs:
        n, a, l, t, b = map(
            int, [x[k] for k in ["n", "aligned", "lemma", "upos", "both"]]
        )
        assert 0 <= b <= min(l, t) <= max(l, t) <= a <= n
    for k in ["n", "both"]:
        assert sum(int(x[k]) for x in docs if x["group"] == "lex") == int(r[k])
    assert int(r["n"]) == 14085
    assert sum(x["gold"] == x[m] for x in domain if x["gold"] != "- -") == int(
        r["domain_correct"]
    )
    assert len([x for x in domain if x["gold"] != "- -"]) == int(r["domain_n"]) == 43
print("OK")
