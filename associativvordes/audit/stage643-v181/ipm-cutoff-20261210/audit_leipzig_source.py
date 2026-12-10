"""Recover the upstream Leipzig wordform edition behind the V181 DE list.

Inputs: official archive
https://downloads.wortschatz-leipzig.de/corpora/deu_mixed-typical_2011_1M.tar.gz
and repository frequency lists/de/deu_lemma_rank_word_ipm_corrected.json.
Run: python audit_leipzig_source.py SOURCE.tar.gz APPROVED.json

This verifies the source fingerprint, not the historical wordform-to-lemma
mapping or case/POS/sense frequencies. Makes no changes to the index.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audit(source, approved):
    source_sha = digest(source)
    approved_sha = digest(approved)
    if source_sha != "ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505":
        raise ValueError("Unexpected corpus archive")
    if approved_sha != "ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a":
        raise ValueError("Unexpected approved list")
    exact, folded = Counter(), Counter()
    stem = "deu_mixed-typical_2011_1M"
    with tarfile.open(source, "r:gz") as archive:
        upstream = archive.extractfile(f"{stem}/{stem}-words.txt")
        if upstream is None:
            raise ValueError("Missing corpus frequency input")
        raw = upstream.read()
    raw_sha = hashlib.sha256(raw).hexdigest()
    if raw_sha != "b3f172d9ce14752852e0eaefa4c472efe73a710725c0a9bac7ad7073cf22cb3c":
        raise ValueError("Unexpected corpus wordforms file")
    for line in io.StringIO(raw.decode("utf-8")):
        _, w, count = line.rstrip("\n").split("\t")
        exact[w] += int(count)
        folded[w.lower()] += int(count)

    reconstructed = {}
    denominator = 6434732
    for row in json.loads(approved.read_bytes()).values():
        (w, ipm), = row.items()
        count = round(ipm * denominator / 1000000)
        if w in reconstructed or round(count * 1000000 / denominator, 6) != ipm:
            raise ValueError(f"Non-reproducible IPM or duplicate spelling: {w!r}")
        reconstructed[w] = count
    shared = reconstructed.keys() & folded.keys()
    exact_count = sum(reconstructed[w] == folded[w] for w in shared)
    singleton_count = sum(reconstructed[w] == folded[w] == 1 for w in shared)
    if (len(reconstructed), sum(reconstructed.values()), len(shared), exact_count,
        singleton_count, len(exact), len(folded), sum(folded.values())) != (
            356443, 6434732, 356443, 315616, 238825, 510064, 488875, 7883994):
        raise ValueError("Source fingerprint mismatch")
    return {
        "source_edition": stem,
        "source_sha256": source_sha,
        "wordforms_sha256": raw_sha,
        "approved_sha256": approved_sha,
        "raw_token_mass": sum(folded.values()),
        "processed_denominator": denominator,
        "approved_spellings_found_in_raw_lowercase": len(shared),
        "counts_already_identical": exact_count,
        "identical_singletons": singleton_count,
        "differing_counts": len(shared) - exact_count,
        "examples": {w: {"raw": folded[w], "approved": reconstructed[w]}
                     for w in ("die", "der", "sein", "werden", "werd", "hatte")},
        "lemma_pipeline_reproduced": False,
        "absence_is_zero": False,
        "index_changed": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("approved", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.archive, args.approved), ensure_ascii=False, sort_keys=True))
