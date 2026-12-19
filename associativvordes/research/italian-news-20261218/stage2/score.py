import json, re, tarfile, unicodedata, difflib, csv
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np

models = "isdt vit spacy stanza_nocharlm stanza_charlm".split()
lex = set("NOUN ADJ VERB ADV".split())


def norm(s):
    return unicodedata.normalize("NFC", s).lower().replace("’", "'")


def read(m, k):
    return json.load(open(f"out/{m}.{k}.json"))


def write(p, rows):
    with open(p + ".tsv", "w") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)


morph = defaultdict(set)
with tarfile.open("data/morph.tgz") as t:
    for row in t.extractfile("current_version/morph-it_048.txt"):
        if b"\t" not in row:
            row = b"\t".join(row.split())
        w, l, *_ = row.decode("latin1").strip("\r\n").split("\t")
        morph[norm(w)].add(norm(l))


def gold(db):
    for block in Path("data/" + db).read_text().strip().split("\n\n"):
        words = []
        mw = []
        for line in block.splitlines():
            r = line.split("\t")
            if r[0].isdigit():
                words.append((norm(r[1]), norm(r[2]), r[3]))
            elif re.fullmatch(r"\d+-\d+", r[0]):
                a, b = map(int, r[0].split("-"))
                mw.append(range(a - 1, b))
        yield words, mw


def align(g, p):
    sm = difflib.SequenceMatcher(
        None, [w[0] for w in g], [norm(w[0]) for w in p], autojunk=False
    )
    return {a + i: b + i for a, b, n in sm.get_matching_blocks() for i in range(n)}


metrics = [
    ["model", "test", "group", "n", "aligned", "lemma", "upos", "both", "both_pct"]
]
details = [["model", "test", "group", "correct", "n", "pct"]]
samples = {}
errors = defaultdict(Counter)
for m in models:
    samples[m] = []
    for db in ["ISDT", "VIT"]:
        docs = list(gold(db))
        freq = Counter(w for g, _ in docs for w, l, t in g)
        stats = defaultdict(Counter)
        extra = defaultdict(Counter)
        for (g, mw), p in zip(docs, read(m, db)["pred"], strict=True):
            a = align(g, p)
            ok = set()
            n = c = 0
            for i, (w, l, t) in enumerate(g):
                if t in ["PUNCT", "SYM"]:
                    continue
                _, pl, pt = p[a[i]] if i in a else ("", "∅", "∅")
                L = norm(pl) == l
                T = pt == t
                if L and T:
                    ok.add(i)
                groups = ["all", t]
                if t in lex:
                    n += 1
                    c += int(L and T)
                    groups.append("lex")
                    if not (L and T):
                        errors[m][l, t, norm(pl), pt] += 1
                    if freq[w] == 1:
                        groups.append("singleton")
                    opts = morph.get(w, set())
                    if len(opts) > 1:
                        groups.append("ambiguous")
                    for key, v in [
                        ("dictionary_coverage", bool(opts)),
                        ("dictionary_has_lemma", l in opts),
                        ("unique", len(opts) == 1),
                        ("multi", len(opts) > 1),
                    ]:
                        extra[key].update(n=1, c=int(v))
                    if len(opts) == 1 and i in a and norm(pl) not in opts:
                        extra["override_gain"].update(n=1, c=int(l in opts))
                        extra["override_loss"].update(n=1, c=int(L))
                    if len(opts) == 1:
                        extra["unique_correct"].update(n=1, c=int(l in opts))
                for k in groups:
                    stats[k].update(
                        n=1, a=int(i in a), l=int(L), t=int(T), c=int(L and T)
                    )
            samples[m].append((n, c))
            extra["lex_precision"].update(n=sum(t in lex for _, _, t in p), c=c)
            for r in mw:
                tags = [g[i][2] for i in r]
                kind = (
                    "prep_article"
                    if tags == ["ADP", "DET"]
                    else (
                        "clitic"
                        if tags[0] in ("AUX", "VERB") and "PRON" in tags
                        else "other"
                    )
                )
                extra[kind].update(
                    n=1,
                    c=int(all(i in ok and a[i] == a[r.start] + i - r.start for i in r)),
                )
        for k, s in sorted(stats.items()):
            metrics.append(
                [m, db, k, *[s[x] for x in "naltc"], round(100 * s["c"] / s["n"], 3)]
            )
        for k, s in sorted(extra.items()):
            details.append([m, db, k, s["c"], s["n"], round(100 * s["c"] / s["n"], 3)])
write("metrics", metrics)
write("details", details)
write(
    "errors",
    [["model", "lemma", "upos", "pred_lemma", "pred_upos", "count"]]
    + [[m, *k, n] for m in models for k, n in errors[m].most_common(20)],
)
dom = [["id", "offset", "word", "gold", *models]]
labels = Path("gold.txt").read_text().splitlines()
pred = [read(m, "domain")["pred"] for m in models]
assert len(labels) == 45 and labels.count("- -") == 2
for i, (row, label) in enumerate(zip(open("data/domain.jsonl"), labels, strict=True)):
    id, s, w, pos = json.loads(row)
    assert s[pos : pos + len(w)] == w
    k = len(re.findall(r"\b" + w + r"\b", s[:pos], re.I))
    vals = []
    for p in pred:
        matches = [norm(l) + " " + t for x, l, t in p[i] if norm(x) == w]
        vals.append(matches[k] if k < len(matches) else "∅")
    dom.append([id, pos, w, label, *vals])
write("domain", dom)
arr = np.array(list(samples.values()))
assert (arr[:, :, 0] == arr[0, :, 0]).all()
N = arr[0, :, 0].sum()
sums = arr[:, :, 1].sum(axis=1)
best = sums.argmax()
rng = np.random.default_rng(6419)
boot = []
for _ in range(2000):
    i = rng.integers(0, arr.shape[1], arr.shape[1])
    boot.append(
        (arr[best, i, 1].sum() - arr[:, i, 1].sum(axis=1)) * 100 / arr[0, i, 0].sum()
    )
ci = np.percentile(boot, [2.5, 97.5], axis=0)
summary = [
    [
        "model",
        "both",
        "n",
        "pct",
        "delta_low_pp",
        "delta_high_pp",
        "domain_correct",
        "domain_n",
    ]
]
for j, m in enumerate(models):
    summary.append(
        [
            m,
            sums[j],
            N,
            round(100 * sums[j] / N, 3),
            *ci[:, j].round(3),
            sum(x[3] == x[j + 4] for x in dom[1:] if x[3] != "- -"),
            43,
        ]
    )
    print(summary[-1])
write("summary", summary)
