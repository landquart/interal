from show import *
from lex import *
from pathlib import Path
from functools import lru_cache


def read(name):
    return csv.DictReader(open(name + ".tsv"), delimiter="\t")


def write(name, fields, rows):
    with open("finish/" + name + ".tsv", "w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(fields.split())
        w.writerows(rows)


cleared = {k: r["reason"] for r in read("decisions") for k in r["lemmas"].split()}
rules = defaultdict(list)
main = {l: r["top_pos"] for l, r in cases.items() if r["reason"] == "etymology"}
branches = {l: {x["group"] for x in et[l, t]} for l, t in main.items()}
for r in read("patterns"):
    l = r["lemma"]
    assert r["group"] in branches[l], l
    rules[l].append(
        (r["group"], *[set(r[s].split()) for s in ("left", "right", "near")])
    )
seen = defaultdict(set)
genders = defaultdict(set)
available = defaultdict(set)
for line in open("it.jsonl", "rb"):
    d = j.loads(line)
    l = d["word"]
    if l not in main or main[l] != "NOUN" or d["pos"] != "noun":
        continue
    group = str(d.get("etymology_number", 0))
    if group not in branches[l]:
        continue
    if all("form_of" in s for s in d["senses"]):
        continue
    available[l].add(group)
    for form in d.get("forms", []):
        if "plural" in form.get("tags", []):
            seen[l, group].add(norm(form["form"]))
    for s in d["senses"]:
        for g in ["masculine", "feminine"]:
            if g in s.get("tags", []):
                genders[l, group].add(g[0])
gmap = defaultdict(dict)
fmap = defaultdict(dict)
for l, gs in available.items():
    if gs != branches[l]:
        continue
    for m, target in [(seen, fmap), (genders, gmap)]:
        if all(m[l, g] for g in gs):
            for val in set.union(*(m[l, g] for g in gs)):
                opts = [g for g in gs if val in m[l, g]]
                if len(opts) == 1:
                    target[l][val] = opts[0]
gender = {(l, id, a): g for l, id, a, g in rows("gender") if l in gmap}
manual = {}
for r in read("examples"):
    l = r["lemma"]
    key = (l, r["record"], int(r["offset"]))
    for x in et[l, "NOUN"]:
        if x["sense_id"] == r["sense_id"]:
            manual[key] = x["group"]
    if r["sense_id"] in ("en-calcio-it-noun-DNQTp2U4", "en-pesca-it-noun-TaZmVc8b"):
        manual[key] = "1"
assert len(manual) == 9
single = {k: r["group"] for r in read("singleton") for k in r["lemmas"].split()}
assert set(single) | {l for l in cleared if cases[l]["kept_top"] == "1"} == {
    l for l in main if cases[l]["kept_top"] == "1"
}
for k, g in single.items():
    assert g in branches[k] or g in {"bad_analysis", "proper", "unproved"}, k
counts = Counter()
examples = {}
src = Counter()
with z.open("homctx.zst", "rt") as f, z.open("finish/homonyms.jsonl.zst", "wb") as out:
    for raw in f:
        l, t, state, r, id, a, left, w, right = j.loads(raw)
        if state != "ok" or t != main[l]:
            continue
        key = (l, id, a)
        form = norm(w)
        votes = defaultdict(list)
        if l in rules:
            left = [norm(x) for x in left]
            right = [norm(x) for x in right]
            for g, L, R, N in rules[l]:
                if (
                    (left and left[-1] in L)
                    or (right and right[0] in R)
                    or N.intersection(left + right)
                ):
                    votes[g].append("context")
            if l == "euro" and left and any(x.isdigit() for x in left[-1]):
                votes["1"].append("number")
        if form != l and form in fmap.get(l, {}):
            votes[fmap[l][form]].append("plural")
        if key in gender and gender[key] in gmap[l]:
            votes[gmap[l][gender[key]]].append("gender")
        if key in manual:
            g, why = manual[key], "reviewed"
        elif l in single:
            g, why = single[l], "single_review"
        elif l in cleared:
            g, why = "joint", cleared[l]
        elif len(votes) == 1:
            g = next(iter(votes))
            why = "+".join(votes[g])
        else:
            g, why = "?", ("conflict" if votes else "no_marker")
        counts[l, g, why] += 1
        src[l, id[0]] += 1
        examples.setdefault((l, g, why), (id, a))
        out.write(j.dumps([l, t, id, a, g, why]) + b"\n")
for l in main:
    assert sum(src[l, s] for s in "LIF") == int(cases[l]["kept_top"]), l
write(
    "branch_counts",
    "lemma pos group method observations example_id offset",
    (
        [l, main[l], g, m, n, *examples[l, g, m]]
        for (l, g, m), n in sorted(counts.items())
    ),
)
print(
    len(main),
    len(cleared),
    Counter(
        {m: sum(n for (k, g, r), n in counts.items() if r == m) for _, _, m in counts}
    ),
)
