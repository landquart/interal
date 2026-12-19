from review import *
from ud import ud
import csv, os
from pathlib import Path

out = Path("output")
out.mkdir(exist_ok=True)


def table(name, cols):
    f = open(out / (name + ".tsv"), "w", encoding="utf8")
    t = csv.writer(f, delimiter="\t", lineterminator="\n")
    t.writerow(cols.split())
    return t.writerow


def write(name, d):
    (out / name).write_bytes(j.dumps(d, option=j.OPT_INDENT_2 | j.OPT_SORT_KEYS))


def add(d, k, ns):
    v = d.setdefault(k, [0, 0, 0])
    for i, n in enumerate(ns):
        v[i] += n


raw = {}
before = Counter()
for l, t, w, a, b, c, mid, id, offset in rows("raw"):
    raw[l, t, w] = [a, b, c]
    before[t] += a + b + c
assert sum(before.values()) == 61658935
repairs = Counter()
delta = 0
plural = Counter()
from itertools import chain

for id, a, b, old, new in chain(rows("patch"), rows("plural")):
    delta += len(old) - 1
    k = "LIF".index(id[0])
    for w, l, t in old:
        raw[l, t, w][k] -= 1
    w, l, t = new
    raw.setdefault((l, t, w), [0, 0, 0])[k] += 1
    if len(old) > 1:
        repairs[norm(w)] += 1
    else:
        plural[norm(w)] += 1
assert all(min(v) >= 0 for v in raw.values())
articulated = []
for (l, t, w), ns in list(raw.items()):
    if norm(w) in ("col", "coi") and t in ("ADP", "DET") and not w.isupper():
        articulated.append([l, t, w, *ns])
        raw[l, t, w] = [0, 0, 0]
        delta -= sum(ns)
        add(raw, ("con", "ADP", "con"), ns)
        add(raw, ("il", "DET", "il" if norm(w) == "col" else "i"), ns)
write("articulated.json", articulated)
adjudicated = {
    ("contago", "NOUN", "contagi"): "contagio",
    ("piu'", "ADV", "piu'"): "più",
    ("nè", "CCONJ", "nè"): "né",
    ("perchè", "SCONJ", "perchè"): "perché",
    ("perchè", "ADV", "perchè"): "perché",
    ("posta", "NOUN", "post"): "post",
    ("sociale", "NOUN", "social"): "social",
}
adjudicated.update(
    {
        (l, t, w): k
        for l, t, w, k in [
            ("microfone", "NOUN", "microfoni", "microfono"),
            ("bikino", "NOUN", "bikini", "bikini"),
            ("selfia", "NOUN", "selfie", "selfie"),
            ("kermessa", "NOUN", "kermesse", "kermesse"),
            ("essere", "AUX", "stia", "stare"),
            ("essere", "AUX", "sto", "stare"),
            ("gia", "ADV", "gia", "già"),
            ("perche", "SCONJ", "perche", "perché"),
            ("poco", "NOUN", "po'", "poco"),
            ("adolescenti", "NOUN", "adolescenti", "adolescente"),
            ("centesimi", "NOUN", "centesimi", "centesimo"),
        ]
    }
)
adjudicated[("d'", "ADP", "d'")] = "di"
adjudicated[("cos'", "PRON", "cos'")] = "cosa"
foreign = {
    "the",
    "of",
    "and",
    "with",
    "for",
    "from",
    "by",
    "this",
    "that",
    "your",
    "you",
    "are",
    "has",
    "was",
    "were",
    "into",
    "their",
    "its",
    "our",
    "they",
    "is",
    "shared",
    "new",
    "which",
    "what",
    "who",
    "how",
    "when",
    "where",
    "but",
    "his",
    "her",
    "have",
    "will",
    "would",
    "should",
    "been",
    "these",
    "those",
    "about",
    "through",
    "under",
    "over",
    "only",
    "than",
    "between",
    "without",
    "there",
    "here",
    "please",
    "their",
    "some",
    "very",
    "much",
    "just",
    "then",
    "too",
    "because",
}
closed = {"ADP", "PRON", "DET", "CCONJ", "SCONJ", "ADV", "AUX", "INTJ", "NUM"}


def decide(l, t, w, original):
    s = status(l, t, w)
    if s in ("proper", "web", "symbol", "nonword"):
        return "drop", s
    if s in ("unknown", "mixed"):
        return "hold", s
    if t == "NOUN" and len(l) == 1:
        return "hold", "letter"
    if t == "PART" or w in foreign and (l, pos(t)) not in heads:
        return "hold", "foreign"
    if (
        original.isupper()
        and len(original) > 1
        and t in ("NOUN", "ADJ")
        and (w, "PROPN") in heads
    ):
        return "hold", "name_collision"
    if (l, t, w) in adjudicated:
        return "ok", "edited"
    if t == "NOUN" and l == "social" and w == "social":
        return "ok", "loan"
    if s == "pass":
        return "ok", "lexicon"
    if t == "ADV" and w.endswith("mente") and (w, "ADV") in heads:
        return "ok", "adverb"
    if t == "VERB" and w.endswith("r") and l == w + "e" and (l, t) in heads:
        return "ok", "apocope"
    if t == "AUX" and l == "essere" and w == "e'":
        return "ok", "accent"
    if ud[l, t, w] and (t in closed or (l, pos(t)) in heads):
        return "ok", "ud"
    return "hold", s


ok = {}
hold = {}
log = Counter()
why = Counter()
base = Counter()
with z.open(out / "decisions.jsonl.zst", "wb") as f:
    for (original, t, w), ns in sorted(raw.items()):
        n = sum(ns)
        if not n:
            continue
        base[t] += n
        l = norm(original)
        form = norm(w)
        state, reason = decide(l, t, form, w)
        key = adjudicated.get((l, t, form), l) if state == "ok" else l
        if reason == "adverb":
            key = form
        if state == "ok":
            add(ok, (key, t), ns)
        if state == "hold":
            add(hold, (key, t), ns)
        log[state, reason] += n
        why[state, reason] += 1
        f.write(j.dumps([original, t, w, *ns, state, reason, key]) + b"\n")
assert sum(base.values()) == sum(log.values()) == sum(before.values()) - delta
write(
    "audit.json",
    dict(
        input=sum(before.values()),
        after=sum(base.values()),
        repaired=dict(repairs),
        plural=sum(plural.values()),
        outcomes={s + "_" + r: [why[s, r], n] for (s, r), n in log.items()},
        kept=sum(map(sum, ok.values())),
        held=sum(map(sum, hold.values())),
        dropped=sum(n for (s, r), n in log.items() if s == "drop"),
    ),
)
ts = table(
    "distribution",
    "lemma upos kept L I F pending pending_L pending_I pending_F etym_groups",
)
groups = defaultdict(list)
branches = table(
    "etymology", "lemma upos group sense_id etymology_excerpt gloss_preview"
)
for l, t in sorted(ok.keys() | hold.keys()):
    a = ok.get((l, t), [0] * 3)
    b = hold.get((l, t), [0] * 3)
    e = et.get((l, pos(t)), {})
    ts([l, t, sum(a), *a, sum(b), *b, len(e)])
    groups[l].append((sum(a), t, sum(b), len(e)))
    if len(e) > 1 and sum(a):
        for no, r in sorted(e.items(), key=lambda x: str(x[0])):
            branches([l, t, no, *[str(x).replace("\n", " ") for x in r]])
main = table("selected", "lemma upos count L I F pending_same_pos")
review = table("unresolved", "lemma reason top_pos kept_top pending_top runner_up_max")
stats = Counter()
for l, choice in sorted(groups.items(), key=lambda x: (-max(y[0] for y in x[1]), x[0])):
    choice.sort(reverse=True)
    n, t, b, e = choice[0]
    runner = max([v + u for v, _, u, _ in choice[1:]] or [0])
    if not n:
        reason = "pending_only"
    elif len(choice) > 1 and choice[1][0] == n:
        reason = "tie"
    elif runner >= n:
        reason = "pos_uncertain"
    elif e > 1:
        reason = "etymology"
    else:
        reason = "selected"
    if reason == "selected":
        main([l, t, n, *ok[l, t], b])
    else:
        review([l, reason, t, n, b, runner])
    stats[reason] += 1
stats["multiple_kept_pos"] = sum(sum(v > 0 for v, *_ in c) > 1 for c in groups.values())
stats["lemma_keys"] = len(groups)
write("stage5.json", dict(stats))
