import re, json, csv

word = re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
texts = [json.loads(r)[1] for r in open("data/timing.jsonl")]
n = sum(len(word.findall(s)) for s in texts)
assert len(texts) == len(set(texts)) == 600
rows = [
    ["model", "words", "seconds", "words_per_sec", "peak_MiB", "identical_sentences"]
]
for m in "spacy vit isdt stanza_nocharlm stanza_charlm".split():
    d = json.load(open(f"out/{m}.speed.json"))
    orig = json.load(open(f"out/{m}.timing.json"))
    same = sum(x == y for x, y in zip(orig["pred"], d["pred"], strict=True))
    assert len(d["pred"]) == 600
    rows.append(
        [
            m,
            n,
            round(d["seconds"], 4),
            round(n / d["seconds"], 1),
            round(d["peak_kib"] / 1024, 1),
            same,
        ]
    )
with open("speed.tsv", "w") as f:
    csv.writer(f, delimiter="\t", lineterminator="\n").writerows(rows)
