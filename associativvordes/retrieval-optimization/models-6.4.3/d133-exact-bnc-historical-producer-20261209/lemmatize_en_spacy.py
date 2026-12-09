import json
import sys
import time
from pathlib import Path
from collections import defaultdict

import spacy


def load_rank_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    items = []
    for row in data.values():
        word, ipm = next(iter(row.items()))
        word = str(word).strip()
        if word:
            items.append((word, float(ipm)))
    return items


def save_rank_json(path, lemma_ipm):
    items = sorted(lemma_ipm.items(), key=lambda x: (-x[1], x[0]))
    result = {
        str(i): {lemma: round(ipm, 6)}
        for i, (lemma, ipm) in enumerate(items, 1)
    }

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")

    return len(items)


def main():
    if len(sys.argv) != 3:
        print("Usage: python lemmatize_en_spacy.py input.json output.json")
        sys.exit(1)

    inp, out = sys.argv[1], sys.argv[2]

    print("Loading spaCy model: en_core_web_sm")
    nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])

    print(f"Loading input: {inp}")
    items = load_rank_json(inp)
    total = len(items)
    print(f"Loaded wordforms: {total}")

    lemma_ipm = defaultdict(float)
    start = time.time()

    words = [w for w, _ in items]
    ipms = [v for _, v in items]

    print("Lemmatizing...")
    for i, doc in enumerate(nlp.pipe(words, batch_size=1000), 1):
        word = words[i - 1]
        ipm = ipms[i - 1]

        if len(doc) > 0:
            lemma = doc[0].lemma_.lower().strip()
        else:
            lemma = word.lower().strip()

        if lemma:
            lemma_ipm[lemma] += ipm

        if i % 5000 == 0 or i == total:
            elapsed = time.time() - start
            speed = i / elapsed if elapsed else 0
            print(f"Processed {i}/{total} | lemmas: {len(lemma_ipm)} | {speed:.1f} words/sec")

    print("Saving output...")
    n = save_rank_json(out, lemma_ipm)

    print("Done")
    print(f"Final lemmas: {n}")
    print(f"Saved to: {out}")


if __name__ == "__main__":
    main()

