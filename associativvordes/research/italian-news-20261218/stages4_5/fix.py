from mw import *
import os, gc

targets = set(
    "sei diversi nulla cui soccorsi rimborsi concorsi discorsi controversi mandorle portafogli egli viceversa mandorla sella arrivederci ddl giancarlo scarsi culla turbodiesel universi aula ella cittadella".split()
)


def collect(i):
    a, b, *_ = items[i]
    with open("../result/corpus.jsonl", "rb") as f:
        f.seek(a)
        records = f.read(b - a).splitlines()
    data = (
        z.ZstdDecompressor()
        .decompress((root / f"parts/{i:05d}.zst").read_bytes())
        .splitlines()
    )
    out = []
    for rec, line in zip(records, data, strict=True):
        r = j.loads(rec)
        id, doc = j.loads(line)
        assert id == r["id"]
        for s in doc:
            if not any(
                len(ws) > 1 and r["text"][a:b].lower() in targets for a, b, ws in s
            ):
                continue
            text = []
            edits = []
            for a, b, ws in s:
                surface = r["text"][a:b]
                if len(ws) > 1 and surface.lower() in targets:
                    edits.append([id, a, b, len(text), [w[:3] for w in ws]])
                    text.append(surface)
                else:
                    text.extend(w[0] for w in ws)
            out.append([text, edits])
    return out


def process(batch):
    doc = nlp([x[0] for x in batch])
    out = []
    for (words, edits), s in zip(batch, doc.sentences, strict=True):
        assert words == [w.text for w in s.words]
        for id, a, b, k, old in edits:
            w = s.words[k]
            out.append([id, a, b, old, [w.text, w.lemma, w.upos]])
    return out


if __name__ == "__main__":
    assert (
        hashlib.file_digest(open("../result/corpus.jsonl", "rb"), "sha256").hexdigest()
        == "7ac0d7839d0a9018f616cf8bc20bde16c0124d327f47a7b2c709152a9d08e06b"
    )
    if not Path("sent.jsonl.zst").exists():
        with mp.Pool(7) as pool, z.open("sent.tmp", "wb") as f:
            for group in pool.imap(collect, range(len(items)), chunksize=12):
                for x in group:
                    f.write(j.dumps(x) + b"\n")
        os.replace("sent.tmp", "sent.jsonl.zst")
    import stanza, torch

    torch.set_num_threads(1)
    nlp = stanza.Pipeline(
        "it",
        dir="../bench/models",
        processors={
            "tokenize": "combined",
            "pos": "combined_nocharlm",
            "lemma": "combined_nocharlm",
        },
        package=None,
        use_gpu=False,
        download_method=None,
        verbose=False,
        tokenize_pretokenized=True,
        pos_batch_size=64,
        pos_batch_maximum_tokens=1600,
    )
    gc.collect()
    gc.freeze()
    data = list(rows("sent"))
    print(len(data), flush=True)
    with mp.get_context("fork").Pool(7) as pool, z.open("patch.tmp", "wb") as f:
        for group in pool.imap(
            process, [data[i : i + 48] for i in range(0, len(data), 48)]
        ):
            for r in group:
                f.write(j.dumps(r) + b"\n")
    os.replace("patch.tmp", "patch.jsonl.zst")
