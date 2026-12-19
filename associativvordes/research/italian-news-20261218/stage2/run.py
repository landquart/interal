import os, sys, json, time, resource, re
from pathlib import Path

name = sys.argv[1]


def data():
    for db in ["ISDT", "VIT"]:
        for block in Path("data/" + db).read_text().strip().split("\n\n"):
            text = next(x[9:] for x in block.splitlines() if x.startswith("# text = "))
            yield db, text
    for db in ("domain", "timing"):
        for x in open("data/" + db + ".jsonl"):
            yield db, json.loads(x)[1]


if name.startswith("stanza"):
    import torch, stanza

    torch.set_num_threads(2)
    package = "combined_" + name[7:]
    nlp = stanza.Pipeline(
        "it",
        dir="models",
        processors={
            "tokenize": "combined",
            "mwt": "combined",
            "pos": package,
            "lemma": "combined_nocharlm",
        },
        package=None,
        use_gpu=False,
        download_method=None,
        tokenize_no_ssplit=True,
        verbose=False,
    )

    def predict(texts):
        for j in range(0, len(texts), 64):
            for doc in nlp.bulk_process(texts[j : j + 64]):
                yield [
                    (w.text, w.lemma, w.upos) for s in doc.sentences for w in s.words
                ]

elif name == "spacy":
    import spacy

    nlp = spacy.load("it_core_news_lg", exclude=["parser", "ner", "senter"])
    print(nlp.pipe_names, flush=True)

    def predict(texts):
        for doc in nlp.pipe(texts, batch_size=128):
            yield [(w.text, w.lemma_, w.pos_) for w in doc if not w.is_space]

else:
    from ufal.udpipe import Pipeline, Model, ProcessingError

    m = Model.load("models/" + name + ".udpipe")
    assert m
    p = Pipeline(m, "tokenize", "", "none", "conllu")

    def predict(texts):
        for t in texts:
            e = ProcessingError()
            s = p.process(t, e)
            assert not e.occurred()
            yield [
                x.split("\t")[1:4] for x in s.splitlines() if x.split("\t")[0].isdigit()
            ]


datasets = {}
for k, t in data():
    datasets.setdefault(k, []).append(t)
if os.getenv("SPEED"):
    datasets = {"warm": datasets["timing"][:32], "speed": datasets["timing"]}
for db, texts in datasets.items():
    start = time.perf_counter()
    pred = list(predict(texts))
    elapsed = time.perf_counter() - start
    assert len(pred) == len(texts)
    print(db, len(texts), elapsed, flush=True)
    json.dump(
        dict(
            pred=pred,
            seconds=elapsed,
            peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        ),
        open(f"out/{name}.{db}.json", "w"),
        ensure_ascii=False,
    )
