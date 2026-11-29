#!/usr/bin/env python3
"""Inspect current frequency assets and compare v5 source observations by language."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import subprocess
import unicodedata

ROOT = Path("associativvordes")
FORMS = {
    "en": "island isle regulation regulationism animation animator son sonnet",
    "de": "bank bankrott regulär reglementierung regulierung rektifizieren purifizieren alter altern",
    "fr": "son sonnet règlement réglementation régulation pêche écrire peche",
    "es": "son reja regla reglamentar escrito escribir banco",
    "it": "pesca pescare pesco scrivere scritto regola",
    "ru": "лук луковый лучник сон сын регуляция звук",
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def normalize(text):
    return unicodedata.normalize("NFC", text.strip().lower())


def audit_file(path, language):
    duplicate_json = 0
    def object_hook(pairs):
        nonlocal duplicate_json
        d = dict(pairs)
        duplicate_json += len(pairs) - len(d)
        return d

    data = json.loads(path.read_bytes(), object_pairs_hook=object_hook)
    mapping = {}
    exact = set()
    counters = Counter()
    examples = {}
    minimum, maximum = None, None
    previous_rank, previous_frequency = 0, math.inf
    for rank, values in data.items():
        counters["rank_rows"] += 1
        if not rank.isdecimal() or int(rank) != previous_rank + 1:
            counters["nonconsecutive_rank"] += 1
        previous_rank = int(rank) if rank.isdecimal() else 0
        if not isinstance(values, dict) or len(values) != 1:
            counters["unexpected_row_shape"] += 1
        if not isinstance(values, dict):
            continue
        for word, ipm in values.items():
            counters["observations"] += 1
            if not isinstance(ipm, (int, float)) or not math.isfinite(ipm) or ipm <= 0:
                counters["nonpositive_or_invalid_ipm"] += 1
                continue
            if ipm > previous_frequency:
                counters["rank_ipm_increase"] += 1
            previous_frequency = ipm
            key = normalize(word)
            if not key:
                counters["empty_after_normalization"] += 1
                continue
            for flag, value in [
                ("exact_duplicate_rows", word in exact),
                ("duplicate_normalized_rows", key in mapping),
                ("normalized_ipm_conflict", key in mapping and mapping[key] != ipm),
                ("not_nfc", unicodedata.normalize("NFC", word) != word),
                ("contains_digit", any(c.isdecimal() for c in word)),
                ("contains_space", any(c.isspace() for c in word)),
                ("ru_without_russian_letters", language == "ru" and not any("А" <= c.upper() <= "Я" or c.upper() == "Ё" for c in word)),
            ]:
                if value:
                    counters[flag] += 1
                    if flag not in examples:
                        examples[flag] = {"form": word, "ipm": ipm, "previous_normalized_ipm": mapping.get(key)}
            mapping[key] = ipm
            exact.add(word)
            minimum = ipm if minimum is None else min(ipm, minimum)
            maximum = ipm if maximum is None else max(ipm, maximum)
    return mapping, {
        "sha256": sha(path), "bytes": path.stat().st_size, "counters": counters,
        "unique_literal_forms": len(exact), "unique_normalized_forms": len(mapping),
        "observed_min_ipm_not_inferred_cutoff": minimum, "max_ipm": maximum,
        "duplicate_raw_json_keys": duplicate_json, "first_examples": examples,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", required=True, choices=sorted(FORMS))
    args = parser.parse_args()
    lang = args.language
    script = 'import {LANGUAGE_SOURCES} from "./associativvordes/js/config-frequency-sources.js"; console.log(JSON.stringify(LANGUAGE_SOURCES));'
    config = json.loads(subprocess.check_output(["node", "--input-type=module", "-e", script]))[lang]
    static = json.loads((ROOT / "search-index/manifest.json").read_bytes())
    old_sources = set(static["languages"][lang]["source_files"])
    maps, report, coverage = {}, {}, {}
    actual_file_names = {p.name for p in (ROOT / "frequency lists" / lang).glob("*.json")}
    for category, entries in config.items():
        for entry in entries:
            descriptor = {"file": entry} if isinstance(entry, str) else entry
            name = descriptor["file"]
            sid = f"{category}/{name}"
            mapping, result = audit_file(ROOT / "frequency lists" / lang / name, lang)
            maps[sid] = mapping
            report[sid] = {**result, "descriptor": descriptor, "static_manifest": sid in old_sources}
            actual_file_names.discard(name)
            coverage[sid] = set()
    unique_forms, counts, source_observations = set(), Counter(), {sid: Counter() for sid in maps}
    for path in sorted((ROOT / f"family-index-v5/members/{lang}").glob("*.json.gz")):
        with gzip.open(path, "rb") as stream:
            groups = json.load(stream)
        for rows in groups.values():
            for row in rows:
                normalized = row.get("normalized")
                counts["rows"] += 1
                unique_forms.add(normalized)
                for observation in row.get("sources") or []:
                    sid = observation.get("id")
                    if sid not in maps:
                        counts["unknown_source_id_observations"] += 1
                        continue
                    expected = maps[sid].get(normalized)
                    status = "present_equal" if expected == observation.get("ipm") else "not_found" if expected is None else "different_ipm"
                    source_observations[sid][status] += 1
    for sid, mapping in maps.items():
        coverage[sid] = {"unique_v5_forms_exact": sum(word in mapping for word in unique_forms),
                         "v5_stored_observations": source_observations[sid]}
    new = set(maps) - old_sources
    added_observed_forms = sum(any(word in maps[x] for x in new) for word in unique_forms)
    added_only_forms = set().union(*(maps[x] for x in new)) - set().union(*(maps[x] for x in maps if x in old_sources))
    print(json.dumps({
        "language": lang, "members_rows": counts, "distinct_v5_normalized_forms": len(unique_forms),
        "corpora": {sid: {**r, **coverage[sid]} for sid, r in report.items()},
        "forms_in_new_sources_missing_from_all_old_current_file_maps": len(added_only_forms),
        "these_forms_also_in_v5": len(unique_forms & added_only_forms),
        "distinct_v5_forms_observed_in_new_sources": added_observed_forms,
        "unchosen_repository_frequency_files": sorted(actual_file_names),
        "controls": {word: {sid: maps[sid].get(normalize(word)) for sid in sorted(maps)} for word in FORMS[lang].split()},
    }, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
