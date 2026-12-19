import os, sys, hashlib, time, collections, resource, re, gc, multiprocessing as mp
from pathlib import Path
import orjson as j, zstandard as z

MODEL = "stanza-1.10.1-es-pos-lemma-combined_nocharlm"
root = Path(__file__).absolute().parent
os.chdir(root)
from split import save,sha
def plan():
    items=j.loads(Path("manifest.json").read_bytes())
    assert sum(r[2] for r in items)==518404 and sum(r[3] for r in items)==257114947
    return items
def records(i,spec):
    p=Path(f"inputs/{i:05}.zst")
    assert sha(p)==spec[1]
    rows=[j.loads(x) for x in z.ZstdDecompressor().decompress(p.read_bytes()).splitlines()]
    assert len(rows)==spec[2]
    return rows

def paths(i):
    p = Path(f"parts/{i:05d}")
    return p.with_suffix(".zst"), p.with_suffix(".json")


def split(s):
    for m in re.finditer(r"[^\n]+", s):
        a, b = m.span()
        while b - a > 6000:
            k = s.rfind(". ", a + 3000, a + 6000)
            if k < 0:
                k = s.rfind(" ", a + 1, a + 6000)
            if k < 0:
                k=a+5999
            yield a, s[a : k + 1]
            a = k + 1
        if s[a:b].strip():
            yield a, s[a:b]


def batches(rows):
    batch = []
    size = 0
    for i, r in enumerate(rows):
        for a, t in split(r[1]):
            if batch and (size + len(t) > 11000 or len(batch) >= 64):
                yield batch
                batch = []
                size = 0
            batch.append((i, a, t))
            size += len(t)
    if batch:
        yield batch


def process(job):
    i, spec = job
    start = time.time()
    p, q = paths(i)
    rows = records(i,spec)
    res = [[] for _ in rows]
    n = sent = 0
    counts = collections.Counter()
    with torch.inference_mode():
        for batch in batches(rows):
            docs = nlp.bulk_process([t for _, _, t in batch])
            for (idx, base, t), doc in zip(batch, docs, strict=True):
                for s in doc.sentences:
                    toks = []
                    sent += 1
                    for tok in s.tokens:
                        a, b = tok.start_char, tok.end_char
                        assert 0 <= a < b <= len(t) and tok.words
                        ws = []
                        for w in tok.words:
                            assert w.text and w.lemma and w.upos
                            counts[w.upos] += 1
                            n += 1
                            ws.append([None if w.text==t[a:b] else w.text, None if w.lemma==w.text else w.lemma, w.upos, w.feats])
                        toks.append([base + a, base + b, ws])
                    res[idx].append(toks)
    assert all(res)
    raw = b"".join(
        j.dumps([r[0], s]) + b"\n" for r, s in zip(rows, res, strict=True)
    )
    save(p, z.ZstdCompressor(level=6).compress(raw))
    meta = dict(model=MODEL,i=i, spec=spec, sha256=sha(p), words=n, sentences=sent, pos=counts)
    save(q, j.dumps(meta, option=j.OPT_SORT_KEYS))
    return (
        i,
        spec[-1],
        n,
        round(time.time() - start, 2),
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
    )


def safe(job):
    try:
        return process(job)
    except Exception:
        import traceback

        Path(f"parts/{job[0]:05d}.err").write_text(traceback.format_exc())
        return job[0], 0, 0, "ERROR", 0


if __name__ == "__main__":
    import fcntl

    lock = open("runner.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    Path("parts").mkdir(exist_ok=True)
    for line in open("sources.tsv"):
        h, f, _ = line.strip().split("\t")
        if f:
            assert sha("../es3/" + f) == h
    items = plan()
    jobs = []
    for i, spec in enumerate(items):
        p, q = paths(i)
        if (
            q.exists()
            and p.exists()
            and (m := j.loads(q.read_bytes()))["spec"] == spec
            and m.get("model")==MODEL
            and m["sha256"] == sha(p)
        ):
            continue
        jobs.append((i, spec))
    print(len(items), len(jobs), flush=True)
    if not jobs:
        sys.exit(0)
    import torch, stanza

    assert stanza.__version__=="1.10.1" and torch.__version__=="2.8.0+cpu"
    torch.set_num_threads(1)
    nlp = stanza.Pipeline(
        "es",
        dir="../es3",
        processors={
            "tokenize": "combined",
            "mwt": "combined",
            "pos": "combined_nocharlm",
            "lemma": "combined_nocharlm",
        },
        package=None,
        use_gpu=False,
        download_method=None,
        verbose=False,
        pos_batch_size=64,
        pos_batch_maximum_tokens=1600,
    )
    gc.collect()
    gc.freeze()
    start = time.time()
    done = 0
    with mp.get_context("fork").Pool(int(sys.argv[1]), maxtasksperchild=60) as pool:
        for r in pool.imap_unordered(safe, jobs):
            done += r[1]
            print(*r, round(done / (time.time() - start)), flush=True)
