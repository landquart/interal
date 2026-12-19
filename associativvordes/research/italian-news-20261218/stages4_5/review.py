from lex import *
import re

forms = defaultdict(set)
heads = set()
et = defaultdict(dict)
for l, t, w, src, *r in rows("dict"):
    forms[w, t].add(l)
    if src in ["M", "K"]:
        heads.add((l, t))
    if src == "K":
        et[l, t][r[0]] = r[1:]
native = defaultdict(dict)
for l, t, i, etexts in rows("native"):
    heads.add((l, t))
    for text in etexts:
        lower = text.lower().strip()
        label = re.match(r"^\(([^)]*)\)|^([a-zàèéìòù ]{2,24}):", lower)
        if label:
            prefix = label[1] or label[2]
            allowed = {
                v
                for key, v in [
                    ("verbal", "VERB"),
                    ("verbo", "VERB"),
                    ("sostantiv", "NOUN"),
                    ("nome comune", "NOUN"),
                    ("avverb", "ADV"),
                    ("aggettiv", "ADJ"),
                    ("preposiz", "ADP"),
                    ("congiunz", "CONJ"),
                    ("pronom", "PRON"),
                    ("articol", "DET"),
                    ("interiez", "INTJ"),
                    ("numeral", "NUM"),
                ]
                if key in prefix
            }
            if allowed and t not in allowed:
                continue
        if lower and "etimologia mancante" not in lower:
            native[l, t][text] = i
for k, e in native.items():
    if len(e) > 1 and len(et.get(k, {})) <= 1:
        et[k] = {
            f"IT{n}": [f"it:{i}", txt[:140], ""]
            for n, (txt, i) in enumerate(e.items(), 1)
        }


def status(l, t, w):
    if t in {"PUNCT", "SYM"}:
        return "symbol"
    if t == "PROPN":
        return "proper"
    if re.search(r"@|https?://|www\.|\.(it|com|net|org)\b", w) and (len(w) > 1):
        return "web"
    if not any(x.isalpha() for x in l) or not any(x.isalpha() for x in w):
        return "nonword"
    if t == "X" or l == "_":
        return "unknown"
    if not all(x.isalpha() or x in "'-" for x in l) or not l[0].isalpha():
        return "mixed"
    p = pos(t)
    opts = forms.get((w, p), ())
    if (l, p) not in heads:
        return "missing"
    if w == l or l in opts:
        return "pass"
    if opts:
        return "conflict"
    return "variant"


if __name__ == "__main__":
    c = defaultdict(Counter)
    for l, t, w, a, b, d, *_ in rows("raw"):
        l, w = norm(l), norm(w)
        s = status(l, t, w)
        if s == "pass" and len(et[l, pos(t)]) > 1:
            s = "multi"
        c[s][(l, t, w if s not in ["pass", "multi", "missing"] else "")] += a + b + d
    for s, r in c.items():
        print(
            s,
            len(r),
            sum(r.values()),
            " ".join("/".join(k) + ":" + str(n) for k, n in r.most_common(45)),
        )
