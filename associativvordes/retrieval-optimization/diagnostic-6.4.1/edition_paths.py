"""Measure typed search in complete per-language Wiktextract exports."""

import argparse
from collections import defaultdict, deque
import gzip
import hashlib
import json
from pathlib import Path
import time

from audit import write_jsonl
from retrieval import check_pin, open_snapshot, proposal_present
from typed_paths import HISTORICAL, chain_anchors, extract

LANGUAGES = {"German": "de", "English": "en", "Spanish": "es",
             "French": "fr", "Italian": "it", "Russian": "ru"}


def stream_edges(path, language, manifest):
    with gzip.open(path, "rb") as stream:
        for line, raw in enumerate(stream, 1):
            article = json.loads(raw)
            if article.get("lang_code") != language:
                raise ValueError(f"{path}:{line} carries another language")
            if not article.get("etymology_templates"):
                yield None
                continue
            packet = {
                "status": "captured", "language": language, "word": article["word"],
                "raw_url": manifest["url"], "edition": "enwiktionary",
                "articles": [{"article": article, "line": line,
                              "raw_sha256": hashlib.sha256(raw).hexdigest()}],
            }
            yield list(extract((packet,), composed=True))


def build(db, archive, manifest, mode):
    """Traverse full seeded graphs before loading any benchmark identities."""
    language = LANGUAGES[manifest["language"]]
    adjacency = defaultdict(list)
    census = edges = 0
    for template_edges in stream_edges(archive, language, manifest):
        census += 1
        for edge in template_edges or ():
            donor = edge["source"][0]
            if donor in HISTORICAL or (mode == "chains" and donor == language):
                adjacency[edge["source"]].append(edge)
                edges += 1

    seeds = defaultdict(dict)
    for query, source, node in chain_anchors(db):
        if source in adjacency:
            seeds[query][source] = node
    for query, heads in seeds.items():
        pending = deque((head, node, ()) for head, node in heads.items())
        visited = set(heads)
        while pending:
            head, anchor, trail = pending.popleft()
            for edge in adjacency.get(head, ()):
                target = edge["target"]
                if target in visited:
                    continue
                visited.add(target)
                route = (*trail, edge)
                if mode == "chains":
                    pending.append((target, anchor, route))
                key = (query, *target)
                if not proposal_present(db, key):
                    yield {"query": query, "language": target[0], "word": target[1],
                           "anchor_node": anchor, "edges": route}
    yield {"census": census, "edges": edges}


def score(path, registry, candidates):
    language = candidates[0]["language"] if candidates else None
    if language is None:
        return []
    with gzip.open(registry / f"{language}.jsonl.gz", "rt", encoding="utf-8") as file:
        scopes = {(r["query"], r["language"], r["word"]): r for r in map(json.loads, file)}
    matched = [(scopes[key], candidate) for candidate in candidates
               if (key := (candidate["query"], candidate["language"], candidate["word"])) in scopes]
    # Open articles for diagnostic scope binding only after full-source construction.
    wanted = {r["edges"][-1]["line"] for _, r in matched}
    articles = {}
    if wanted:
        with gzip.open(path, "rb") as stream:
            for i, raw in enumerate(stream, 1):
                if i in wanted:
                    articles[i] = json.loads(raw)
                if len(articles) == len(wanted):
                    break
    return [
        {"id": scope["id"], "state": scope["state"], "path": candidate,
         "source_pos": articles[candidate["edges"][-1]["line"]]["pos"],
         "exact_pos": articles[candidate["edges"][-1]["line"]]["pos"] == scope["pos"]}
        for scope, candidate in matched
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    check_pin(args.archive, manifest["sha256"])
    with open_snapshot(args.inputs) as db:
        started = time.monotonic()
        output = list(build(db, args.archive, manifest, "chains"))
        census = output.pop()
        hits = score(args.archive, args.registry, output)
    directory = args.output / LANGUAGES[manifest["language"]]
    write_jsonl(directory / "candidates.jsonl.gz", output)
    write_jsonl(directory / "development-matches.jsonl", hits)
    receipt = {"source": manifest, **census, "new_pairs": len(output),
               "development_matches": len(hits), "seconds": time.monotonic() - started}
    (directory / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(receipt, flush=True)


if __name__ == "__main__":
    main()
