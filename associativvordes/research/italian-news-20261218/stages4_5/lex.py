import unicodedata as u, tarfile, orjson as j, zstandard as z, hashlib
from collections import defaultdict, Counter


def norm(w):
    return u.normalize("NFC", w.lower().replace("’", "'").replace("ʼ", "'"))


def rows(file):
    with z.open(file + ".jsonl.zst", "rt", encoding="utf8") as f:
        for line in f:
            yield j.loads(line)


def pos(t):
    return {"AUX": "VERB", "SCONJ": "CONJ", "CCONJ": "CONJ"}.get(t, t)


if __name__ == "__main__":
    morph = "../bench/data/morph.tgz"
    for p, h in [
        (morph, "b137343dc095e038ebfaef7c743185e85ec35f5322a1b8629b600e6e898c7024"),
        (
            "it.jsonl",
            "f112deb9747b7f33f4247da4999dfba0aa739bb4aaff9dd42fdf0615918a9c11",
        ),
    ]:
        assert hashlib.file_digest(open(p, "rb"), "sha256").hexdigest() == h
    mp = dict(
        VER="VERB",
        MOD="VERB",
        AUX="VERB",
        CAU="VERB",
        ASP="VERB",
        SMI="VERB",
        NOUN="NOUN",
        NPR="PROPN",
        ADJ="ADJ",
        ADV="ADV",
        PRE="ADP",
        CON="CONJ",
        INT="INTJ",
        DET="DET",
        ART="DET",
        PRO="PRON",
    )
    kp = dict(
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
    with z.open("dict.jsonl.zst", "wb") as out:

        def emit(x):
            out.write(j.dumps(x) + b"\n")

        with tarfile.open(morph) as tar:
            for row in tar.extractfile("current_version/morph-it_048.txt"):
                s = row.decode("latin1").rstrip().split("\t")
                w, l, t = (s if len(s) >= 3 else row.decode("latin1").split())[:3]
                tag = mp.get(t.split(":")[0].split("-")[0])
                if tag:
                    emit([norm(l), tag, norm(w), "M"])
        for line in open("it.jsonl", "rb"):
            d = j.loads(line)
            tag = kp.get(d["pos"])
            w = d["word"]
            if not tag or " " in w:
                continue
            for sense in d["senses"]:
                if "form_of" in sense:
                    for e in sense["form_of"]:
                        emit([norm(e["word"]), tag, norm(w), "F"])
            ss = [
                s
                for s in d["senses"]
                if "form_of" not in s
                and not set(s.get("tags", [])) & {"form-of", "misspelling", "typo"}
            ]
            if not ss:
                continue
            if tag != "PROPN" and w[0].isupper():
                continue
            l = norm(w)
            emit(
                [
                    l,
                    tag,
                    l,
                    "K",
                    d.get("etymology_number", 0),
                    ss[0].get("id", ""),
                    d.get("etymology_text", "")[:140],
                    (ss[0].get("glosses") or [""])[0][:70],
                ]
            )
            for form in d.get("forms", []):
                if "form" in form and " " not in form["form"]:
                    emit([l, tag, norm(form["form"]), "F"])
