import json, re, hashlib, random, collections, orjson

random.seed(6419)
b = collections.defaultdict(list)
q = collections.defaultdict(list)
pat = re.compile(
    r"\b(porta|stato|fatto|passato|legge|lavoro|partita|corso|posto|visto|diritto|dati|parte|piano|conto|secondo|presente|scritto|risposta|potere)\b"
)
for l in open("../result/corpus.jsonl", "rb"):
    d = orjson.loads(l)
    src = d["id"][0]
    if len(b[src]) > 1200 and len(q[src]) > 1200:
        continue
    for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ú])|\n", d["text"]):
        if not 75 <= len(s) <= 205 or not s[0].isupper() or s[-1] not in ".!?":
            continue
        b[src].append((d["id"], s))
        m = pat.search(s)
        if m:
            q[src].append((d["id"], s, m[0], m.start()))
        break
seen = collections.Counter()
with open("data/domain.jsonl", "w") as f, open("data/timing.jsonl", "w") as g:
    for src in "LIF":
        k = 0
        for x in random.sample(q[src], len(q[src])):
            if seen[x[2]] >= 3:
                continue
            seen[x[2]] += 1
            print(x[2], x[1])
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
            k += 1
            if k == 15:
                break
        for x in random.sample(b[src], 200):
            g.write(json.dumps(x, ensure_ascii=False) + "\n")
