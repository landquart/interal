from show import *
from lex import *
from pathlib import Path

out = Path("finish")


def read(p):
    return csv.DictReader(open(p + ".tsv"), delimiter="\t")


def write(p, header, data):
    with open(out / (p + ".tsv"), "w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header.split())
        w.writerows(data)


invalid = {k: r["reason"] for r in read("invalid") for k in r["lemmas"].split()}
assert set(invalid) <= set(cases)
orig = defaultdict(Counter)
expected = Counter()
source = Counter()
hold = Counter()
for r in tsv("distribution"):
    l, t = r["lemma"], r["upos"]
    if l not in cases:
        continue
    for s in "LIF":
        n = int(r[s])
        orig[l][t] += n
        source[l, t, s] = n
        hold[l, t] += int(r["pending_" + s])
        expected[l, t, s, "ok"] += n
        expected[l, t, s, "hold"] += int(r["pending_" + s])
manual = {
    (r["record"], int(r["offset"]), r["lemma"], r["from"]): r["to"]
    for r in read("corrections")
}
recovered = {
    (r["record"], int(r["offset"]), r["old"], "NOUN"): r["new"]
    for r in read("finish/recovered")
}
transfer = Counter()
verified = Counter()
validate = Counter()
counts = Counter()
used = set()
recount = defaultdict(Counter)
by_src = Counter()
models = defaultdict(Counter)
for l, t, state, r, id, a, w, l1, p1, l2, p2 in rows("finish/retag"):
    k = (id, a, l, t)
    verified[l, t, id[0], state] += 1
    if k in recovered:
        assert state == "hold"
        hold[l, t] -= 1
        if recovered[k] == l:
            recount[l][t] += 1
            by_src[l, t, id[0]] += 1
            counts["context_recovered"] += 1
        else:
            transfer[id[0]] += 1
            counts["moved_primarie"] += 1
        continue
    if state == "hold":
        counts["withheld"] += 1
        if l1 == l2 == l and p1 == p2:
            validate[l, p1] += 1
        continue
    if k in manual:
        choice = manual[k]
        used.add(k)
        counts["editorial"] += 1
    elif l1 == l2 == l and p1 == p2 and p1 != t and orig[l][p1] > 0:
        choice = p1
        counts["two_models_same_lemma"] += 1
    else:
        choice = t
        counts["unchanged"] += 1
    if choice != "-":
        recount[l][choice] += 1
        by_src[l, choice, id[0]] += 1
    models[l][p1, p2] += 1
assert used == set(manual)
assert verified == Counter(
    {k: v for k, v in expected.items() if cases[k[0]]["reason"] != "etymology"}
)
branches = defaultdict(Counter)
how = defaultdict(set)
for r in read("finish/branch_counts"):
    l = r["lemma"]
    branches[l][r["group"]] += int(r["observations"])
    how[l].add(r["method"])
result = []
primary = []
review = []
pos_table = []
stats = Counter()
for l, r in cases.items():
    why = r["reason"]
    h = why == "etymology"
    c = orig[l] if h else recount[l]
    n = max(c.values(), default=0)
    winners = sorted(t for t, v in c.items() if v == n and v)
    label = "|".join(winners)
    evidence = ""
    for p in sorted(orig[l]):
        pos_table.append(
            [
                l,
                p,
                orig[l][p],
                c[p],
                hold[l, p],
                validate[l, p] if not h else "",
                *[source[l, p, s] if h else by_src[l, p, s] for s in "LIF"],
            ]
        )
    if h:
        assert sum(branches[l].values()) == n
        gs = set(branches[l])
        evidence = ",".join(sorted(gs))
        if gs == {"joint"}:
            decision = "lexical_review"
        elif gs == {"proper"} or gs == {"bad_analysis"}:
            decision = "reject_analysis"
        elif gs == {"unproved"}:
            decision = "exclude_context"
        elif "single_review" in how[l] and len(gs) == 1:
            decision = "sense_review"
        elif len(gs) > 1 and "?" not in gs:
            decision = "separate_readings"
        else:
            decision = "exclude_homonym"
    elif not n:
        decision = "reject_analysis"
    elif len(winners) > 1:
        decision = "equal_maximum"
    elif (l, label) in et:
        decision = "exclude_homonym"
    elif any(c[t] + validate[l, t] >= n for t in orig[l] if t != label):
        decision = "model_conflict"
    else:
        decision = "pos_review"
    if l in invalid:
        decision = "noncanonical"
        evidence = invalid[l]
    keep = decision in ("pos_review", "lexical_review", "sense_review")
    stats[decision] += 1
    result.append(
        [l, why, decision, label, n, sum(orig[l].values()), sum(c.values()), evidence]
    )
    if keep:
        ns = [source[l, label, s] if h else by_src[l, label, s] for s in "LIF"]
        assert sum(ns) == n
        primary.append([l, label, n, *ns, hold[l, label], decision, evidence])
    else:
        review.append(result[-1])
assert sum(transfer.values()) + counts["context_recovered"] == len(recovered)
for r in tsv("selected"):
    if r["lemma"] == "primarie":
        for s in "LIF":
            r[s] = int(r[s]) + transfer[s]
        r["count"] = int(r["count"]) + sum(transfer.values())
    primary.append(
        [
            r["lemma"],
            r["upos"],
            int(r["count"]),
            *[int(r[s]) for s in "LIF"],
            int(r["pending_same_pos"]),
            "recovered" if r["lemma"] == "primarie" else "base",
            "",
        ]
    )
assert len(result) == 2160 and len(primary) == len(
    set(x[0] for x in primary)
) == 45993 - len(review)
write(
    "italian",
    "lemma upos count L I F pending_same_pos decision group",
    sorted(primary, key=lambda x: (-x[2], x[0])),
)
cols = "lemma original_reason decision leading_upos max_count original_kept reviewed_kept observed_groups"
write("decisions", cols, result)
write("exceptions", cols, review)
write(
    "pos",
    "lemma upos original reviewed pending model_agreement_pending L I F",
    pos_table,
)
report = dict(
    actions=counts,
    decisions=stats,
    selected=len(primary),
    excluded=len(review),
    added=len(primary) - 43833,
    contexts=sum(verified.values()),
    homonym_occurrences=sum(sum(c.values()) for c in branches.values()),
)
(out / "report.json").write_bytes(
    j.dumps(report, option=j.OPT_INDENT_2 | j.OPT_SORT_KEYS)
)
print(report)
