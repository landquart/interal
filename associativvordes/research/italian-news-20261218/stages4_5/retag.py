from lex import *
from ufal.udpipe import Model, Sentence, ProcessingError
from pathlib import Path
import multiprocessing as mp

models = []
for row in open("udpipe.tsv"):
    h, name, url = row.strip().split("\t")
    if name.endswith(".udpipe"):
        p = "../bench/" + name
        assert hashlib.file_digest(open(p, "rb"), "sha256").hexdigest() == h
        models.append(Model.load(p))
assert len(models) == 2 and all(models)


def tag(raw):
    l, t, state, why, id, a, k, x = j.loads(raw)
    pred = []
    for model in models:
        s = Sentence()
        for w in x:
            s.addWord(w)
        error = ProcessingError()
        assert model.tag(s, model.DEFAULT, error) and not error.occurred()
        w = s.words[k + 1]
        pred.extend([norm(w.lemma), w.upostag])
    return j.dumps([l, t, state, why, id, a, x[k], *pred]) + b"\n"


if __name__ == "__main__":
    with mp.Pool(7) as pool, z.open("posctx.zst", "rt") as f, z.open(
        "finish/retag.jsonl.zst", "wb"
    ) as g:
        for i, r in enumerate(pool.imap(tag, f, chunksize=80)):
            g.write(r)
            if i % 10000 == 0:
                print(i, flush=True)
