"""Recover bounded native BNC observations without substituting for approved lemma IPM.

Native inputs are from Serge Sharoff's robust repository at
0c167487798b804c9128f4bf35558ea8fc1772df (bnc-doc.num.xz, bnc-clean2.num).
The approved project input is en/bnc-clean2.lemmatized_spacy_ipm6.json.
The verified V181 SQLite is read only. Pass the four paths in that order.
"""
import argparse
from collections import Counter
import hashlib
import json
import lzma
from pathlib import Path
import sqlite3

SOURCE = "en/bnc-clean2.lemmatized_spacy_ipm6.json"
HASHES = (
    "c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040",
    "5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e",
    "2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f",
    "79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff",
)


def audit(document, clean, approved, snapshot):
    for p, expected in zip((document, clean, approved, snapshot), HASHES):
        with p.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(f"Unverified input: {p.name}")
    raw, docs = Counter(), Counter()
    rows = 0
    with lzma.open(document, "rt", encoding="utf-8") as f:
        for line in f:
            word, count, _ = line.split()
            raw[word] += int(count)
            docs[word] += 1
            rows += 1
    if (rows, len(raw), sum(raw.values())) != (13183627, 363828, 104778375):
        raise ValueError("Incomplete native series")
    official = {}
    with clean.open(encoding="utf-8") as f:
        for line in f:
            word, n, adjusted, _, docfreq = line.split()
            n, adjusted, docfreq = int(n), int(adjusted), int(docfreq)
            if word in official or (raw[word], docs[word]) != (n, docfreq):
                raise ValueError(f"Native counts disagree for {word!r}")
            official[word] = (n, adjusted)
    if len(official) != 109083:
        raise ValueError("Upstream row count changed")
    values = {w: p for block in json.loads(approved.read_bytes()).values()
              for w, p in block.items()}
    denominator = 95796123
    counts = {w: round(p * denominator / 1000000) for w, p in values.items()}
    max_rounding_error = max(abs(p - counts[w] * 1000000 / denominator)
                             for w, p in values.items())
    if (len(values), sum(counts.values())) != (79804, denominator) or max_rounding_error >= 2e-6:
        raise ValueError("Processed numerator lattice not reproduced")
    shared = counts.keys() & official.keys()
    raw_matches = sum(counts[w] == official[w][0] for w in shared)
    adjusted_matches = sum(counts[w] == official[w][1] for w in shared)
    excluded = raw.keys() - official.keys()
    with sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        scopes = list(db.execute("""
            SELECT lexeme_id, word, EXISTS(SELECT 1 FROM membership m
              WHERE m.lexeme_id=s.lexeme_id)
            FROM ipm_lexeme_source s WHERE source_id=? AND ipm_upper IS NULL
            ORDER BY lexeme_id
        """, (SOURCE,)))
    missing_states = Counter((bool(raw[w.lower()]), w.lower() in official)
                             for _, w, member in scopes if member)
    return {
        "native_rows": rows, "native_words": len(raw), "verified_clean_comparisons": len(official),
        "raw_token_mass": sum(raw.values()), "native_words_omitted_from_clean": len(excluded),
        "raw_tokens_omitted_from_clean": sum(raw[w] for w in excluded),
        "largest_raw_count_omitted_from_clean": max(raw[w] for w in excluded),
        "clean_minimum_document_frequency": min(docs[w] for w in official),
        "inferred_processed_denominator": denominator, "approved_numerator_max_error": max_rounding_error,
        "shared_surface_spellings": len(shared), "same_raw_numerator": raw_matches,
        "same_adjusted_numerator": adjusted_matches,
        "examples": {w: {"native_raw": raw[w], "native_docs": docs[w],
                          "upstream_adjusted": official[w][1] if w in official else None,
                          "approved_head_ipm": values.get(w), "approved_inferred_numerator": counts.get(w)}
                      for w in ("stade", "stades", "fanac", "of", "with")},
        "confirmed_membership_profiles_with_unknown_bnc_upper": sum(bool(x[2]) for x in scopes),
        "native_positive_and_published": missing_states[(True, True)],
        "native_positive_but_not_published": missing_states[(True, False)],
        "not_in_native_checked_headword": missing_states[(False, False)],
        "frequency_changed": False, "global_lemma_corpus_bound_proved": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("document", "clean", "approved", "snapshot"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    print(json.dumps(audit(a.document, a.clean, a.approved, a.snapshot), sort_keys=True))
