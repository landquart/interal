"""Interal Italian news, stage 6. Run from the stage6 directory."""

import csv, json, hashlib, os
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import zstandard as zstd

ROOT = Path("../it45")
KEYS = "LIF"
LABELS = ["Leipzig", "IlPost", "Fanpage", "total"]


def locked():
    for line in Path("inputs.sha256").read_text().splitlines():
        h, name = line.split("  ")
        with open(name, "rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != h:
                raise ValueError(name)


def data(name):
    with open(ROOT / name, encoding="utf8", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")


def block(name):
    with zstd.open(ROOT / (name + ".jsonl.zst"), "rt", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def included(tag):
    return tag not in ("PUNCT", "SYM")


def rate(n, total):
    return str(
        (Decimal(n) * 1000000 / total).quantize(
            Decimal("0.000001"), rounding=ROUND_HALF_UP
        )
    )


def calculate():
    locked()
    info = json.loads(Path("stage3.json").read_text())
    base = [info["sources"][k]["nonpunct"] for k in KEYS]
    delta = [0, 0, 0]
    for name in ["patch", "plural"]:
        for ident, a, b, old, new in block(name):
            delta[KEYS.index(ident[0])] += int(included(new[2])) - sum(
                included(x[2]) for x in old
            )
    art = [0, 0, 0]
    for l, t, w, *ns in json.loads((ROOT / "output/articulated.json").read_text()):
        assert t in ("ADP", "DET")
        for i, n in enumerate(ns):
            art[i] += n
    den = [sum(x) for x in zip(base, delta, art)]
    den.append(sum(den))
    tags = Counter()
    seen = set()
    sums = [0] * 4
    zeros = [0] * 4
    rare = 0
    fields = (
        ["lemma", "upos"]
        + [x + y for x in LABELS for y in ("_count", "_ipm")]
        + ["pending_same_pos", "decision", "group"]
    )
    with open("italian.tsv.tmp", "w", encoding="utf8", newline="") as f:
        write = csv.writer(f, delimiter="\t", lineterminator="\n").writerow
        write(fields)
        for r in data("finish/italian.tsv"):
            l, t = r["lemma"], r["upos"]
            ns = [int(r[k]) for k in KEYS] + [int(r["count"])]
            assert l not in seen and min(ns) >= 0 and sum(ns[:3]) == ns[3] > 0
            seen.add(l)
            tags[t] += 1
            rare += ns[3] == 1
            v = [l, t]
            for i, n in enumerate(ns):
                sums[i] += n
                zeros[i] += n == 0
                v.extend([n, rate(n, den[i])])
            write(v + [r["pending_same_pos"], r["decision"], r["group"]])
    assert len(seen) == 44685 and sum(sums[:3]) == sums[3] == 45935190
    assert not seen.intersection(r["lemma"] for r in data("finish/exceptions.tsv"))
    os.replace("italian.tsv.tmp", "italian.tsv")
    names = [
        "stage3_nonpunct",
        "corrections_net",
        "articulated_net",
        "N",
        "selected_count",
        "zero_counts",
        "one_occurrence_ipm",
    ]
    with open("denominators.tsv", "w", encoding="utf8", newline="") as f:
        write = csv.writer(f, delimiter="\t", lineterminator="\n").writerow
        write(["source", *names])
        for i, k in enumerate(LABELS):
            write(
                [
                    k,
                    *[x[i] if i < 3 else sum(x) for x in (base, delta, art)],
                    den[i],
                    sums[i],
                    zeros[i],
                    rate(1, den[i]),
                ]
            )
    report = dict(
        stage5_commit="d3b92f5f38f2e5b97de41449e401be1de0a961e8",
        lemmas=len(seen),
        hapax=rare,
        upos=tags,
        denominators=dict(zip(LABELS, den)),
        selected_counts=dict(zip(LABELS, sums)),
        IPM_digits=6,
        frequency_cutoff=None,
    )
    Path("summary.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    calculate()
