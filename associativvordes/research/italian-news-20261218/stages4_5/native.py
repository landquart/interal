from lex import *

mapping = dict(
    verb="VERB",
    noun="NOUN",
    name="PROPN",
    adj="ADJ",
    adv="ADV",
    prep="ADP",
    conj="CONJ",
    intj="INTJ",
    pron="PRON",
    article="DET",
    det="DET",
    particle="PART",
    num="NUM",
)
with z.open("native.jsonl.zst", "wb") as f:
    for i, line in enumerate(open("native.jsonl", "rb"), 1):
        d = j.loads(line)
        t = mapping.get(d["pos"])
        w = d["word"]
        if not t or " " in w or not w or t != "PROPN" and w[0].isupper():
            continue
        if set(d.get("tags", [])) & {"form-of", "misspelling", "typo"}:
            continue
        if not any("form_of" not in s for s in d["senses"]):
            continue
        f.write(j.dumps([norm(w), t, i, d.get("etymology_texts", [])]) + b"\n")
