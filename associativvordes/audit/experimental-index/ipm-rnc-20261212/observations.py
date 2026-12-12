"""Checked NKRJa main-corpus capture + scoped, versioned lemma observations."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path


DIR = Path(__file__).resolve().parent
ASSOC = DIR.parents[2]
OBS = ASSOC / "frequency lists/ru/observations"
PREVIOUS = OBS / "rnc-main-20261211.targeted-ipm6.json"
SUPPLEMENT = OBS / "rnc-main-20261212.supplement.json"
OLD = "ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json"
PROFILE = "rnc-main-426191860-20261212"
NEW = "ru/observations/" + PROFILE + ".ipm6.json"
TOKENS, TEXTS = 426191860, 140695
INPUTS = {
    PREVIOUS: "e0f9f71e6bd71600ac46e1f5b5dc6546ad7e5b825e7ce14572ef7557a0e39199",
    SUPPLEMENT: "5d491ab7747e96e875fb7671f0b291ac6ea17beabcca5d798b2bcb8b83a37248",
}
# Exact D344 display labels, not a rule for stripping arbitrary parentheses.
LABELS = {
    "волюм (том книги, устар.)": "волюм",
    "капасите (устар.)": "капасите",
    "капаситет (устар.)": "капаситет",
    "ридикюльно (смешно, устар.)": "ридикюльно",
    "ридикюльный (смешной, устар.)": "ридикюльный",
    "фон (единица уровня громкости)": "фон",
}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def absolute_total(text):
    """Read EXACT example counts; no page counts, estimates or sampled panels."""
    if re.search(r"случайн|выборк|примерно|около|более|меньше|[~≈><]", text, re.I):
        raise ValueError("estimated or sampled total")
    hits = re.findall(r"(?<![\d.,])(?<!\d\s)(\d{1,3}(?:[ ,.'\u00a0\u202f\u2009]\d{3})+|\d+)"
                      r"\s+пример(?:а|ов)?\b", text, re.I)
    need(len(hits) == 1, "ambiguous or missing example counter")
    return int(re.sub(r"\D", "", hits[0]))


def fold(word):
    return unicodedata.normalize("NFC", word).replace("ё", "е")


def ipm(n):
    need(type(n) is int and 0 <= n <= TOKENS, "bad corpus count")
    return ((2 * n * 10**12 + TOKENS) // (2 * TOKENS)) / 1_000_000


def verify_batch(row):
    q = row["query"].split("|")
    c = row["head_counts"]
    need(len(q) == len(c) == len({fold(w) for w in q}) and all(q), "query alignment")
    need(all(x is None or type(x) is int and 0 < x <= TOKENS for x in c), "count, not rounded IPM")
    need([fold(w) for w, n in zip(q, c) if n] == row["returned_heads"], "head alignment")
    need(sum(x for x in c if x) == row["response_total"], "incomplete frequency table")
    need(sum(bool(x) for x in c) == row.get("returned_count", len(c)), "row count")
    need(re.fullmatch(r"[a-f0-9]{64}", row["search_url_sha256"]), "query receipt")
    check = 0
    for char in row["query"] + "=" + " ".join(str(x) if x else "" for x in c):
        check = (257 * check + ord(char)) % 2147483647
    need(check == row["transfer_checksum"], "transcription error")
    return dict(zip(q, c))


def read_observations(pairs):
    """Return all count observations, additional evidence rows and atomic source data."""
    for f, digest in INPUTS.items():
        need(sha(f) == digest, f"source hash: {f.name}")
    prev, new = (json.loads(f.read_text(encoding="utf-8")) for f in INPUTS)
    for data in (prev, new):
        need((data["source"]["tokens"], data["source"]["texts"]) == (TOKENS, TEXTS), "corpus edition")
    need(prev["source"]["historical_source_id"] == OLD and new["previous"]["sha256"] == INPUTS[PREVIOUS],
         "wrong source lineage")
    need(new["source"]["tagging"] == "main", "preferred analyses required")
    old_ids = {k: v["word"] for k, v in pairs.items() if v["ipm_upper"] is None}
    need(len(pairs) == 1740 and len(old_ids) == 620, "D344 scope")
    linked, heads, grammar, absent = {}, {}, {}, set()
    for b in prev["batches"]:
        rows = [r for r in prev["observations"] if r["query_batch"] == b["batch"]]
        need(len(rows) == b["queried_heads"] and sorted(b["query"].split("|")) == sorted(x["word"] for x in rows)
             and sum(x["count"] for x in rows) == b["returned_count_sum"], "initial batch")
        for r in rows:
            w = r["word"]
            need(w not in heads and fold(w) == fold(r["returned_head"]) and ipm(r["count"]) == r["ipm"],
                 "initial count/head")
            need((w == "альтер эго") == (r["scope"] == "exact_phrase"), "phrase scope")
            for key in r["lexemes"]:
                i, txt = key["lexeme_id"], key["recorded_word"]
                need(i not in linked and LABELS.get(txt, txt) == w, "initial alignment")
                linked[i] = txt
            if not r["count"]:
                absent.add(w)
            heads[w] = {"count": r["count"], "scope": r["scope"], "batch": "original:" + str(b["batch"])}
    need(linked == old_ids and len(heads) == 567 and len(absent) == 79, "historical IDs")
    need(sum(LABELS.get(w, w) not in absent for w in linked.values()) == 531, "historical positives")
    need([x["batch"] for x in new["batches"] + new["pos_batches"]] == list(range(1, 42)), "batch sequence")
    flat = [n for b in new["batches"][:21] for n in b["head_counts"]]
    need([sum(flat[:41]), sum(flat[41:136]), sum(flat)] == [253865, 296754, 5262858], "restored controls")
    checked = set()
    for row in new["batches"]:
        b, counts = row["batch"], verify_batch(row)
        if b <= 21:
            for w, n in counts.items():
                need(w not in heads and n, "unexpected absent/duplicate additional head")
                heads[w] = {"count": n, "scope": "lemma", "batch": f"supplement:{b}"}
        elif b in (22, 23):
            # Two independent unions of previously absent forms + positive controls.
            # The entire returned total must be consumed by the two known controls.
            positive = {w for w, n in counts.items() if n}
            need(len(positive) == 2 and all(counts[w] == heads[w]["count"] for w in positive), "controls")
            for w, n in counts.items():
                if n is None:
                    need(w in absent and w not in checked, "unverified no-hit identity")
                    checked.add(w)
                    heads[w]["zero_control"] = b
        elif b == 24:
            for w, n in counts.items():
                match, = [h for h in heads if fold(h) == w]
                need(heads[match]["count"] == (n or 0), "ambiguous е/ё")
        else:
            extra = {w: {"count": n, "scope": "lemma", "batch": "supplement:25"}
                     for w, n in counts.items() if n is not None}
    need(checked == absent and len(heads) == 1584 and not heads.keys() & extra.keys(), "control scope")
    for row in new["pos_batches"]:
        for w, n in verify_batch(row).items():
            need(w in heads and w not in grammar and 0 < n <= heads[w]["count"], "POS outside head")
            grammar[w] = {"count": n, "pos": row["pos"], "batch": row["batch"]}
    need(len(grammar) == 543, "POS scope")
    ids = defaultdict(list)
    for i, v in sorted(pairs.items()):
        ids[LABELS.get(v["word"], v["word"])].append(i)
    need(ids.keys() == heads.keys(), "gaps or unrelated observations")
    for w, o in heads.items():
        o.update(ipm=ipm(o["count"]), ids=ids[w])
        if w in grammar:
            o["grammar"] = grammar[w]
    source = dict(schema="interal-targeted-lemma-counts/1", source=NEW, tokens=TOKENS, texts=TEXTS,
                  complete_vocabulary=False, preferred_analyses=True, coverage="D344: 1740 RU records",
                  inputs={p.name: h for p, h in INPUTS.items()}, observations=heads, controls=extra)
    return heads, extra, source
