#!/usr/bin/env python3
"""Characterize the supplied Wiktextract snapshot and compare graphical coverage."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import unicodedata

LANGS = ("en", "de", "fr", "es", "it", "ru")
KEYS = ("senses", "etymology_text", "etymology_texts", "etymology_templates",
        "etymology_links", "etymology_number", "forms", "derived", "translations", "sounds")
PROBES = {"лук", "луковый", "лучник", "pêche", "péché", "pesca", "Bank", "son", "sonnet", "reja"}


def norm(word):
    return unicodedata.normalize("NFC", word.strip().lower())


def run(path, v5):
    languages, totals = Counter(), Counter()
    fields, senses, pos, keys = [defaultdict(Counter) for _ in range(4)]
    tested = defaultdict(list)
    with gzip.open(path, "rb") as stream:
        for number, line in enumerate(stream, 1):
            totals["physical_jsonl_lines"] += 1
            try:
                row = json.loads(line)
            except (ValueError, UnicodeError):
                totals["invalid_json_or_unicode"] += 1
                continue
            word, lang = row.get("word"), row.get("lang_code")
            if not isinstance(word, str) or not isinstance(lang, str):
                totals["without_word_language_pair"] += 1
                totals["redirect_rows"] += "redirect" in row
                continue
            languages[lang] += 1
            if lang not in LANGS:
                continue
            key = norm(word)
            keys[lang][key] += 1
            pos[lang][row.get("pos") or "none"] += 1
            fields[lang].update(key for key in KEYS if row.get(key))
            fields[lang]["nfc_or_original_case_differs_from_lower_key"] += word != key
            for sense in row.get("senses") or []:
                senses[lang]["total"] += 1
                senses[lang]["definition_or_gloss"] += bool(sense.get("glosses") or sense.get("raw_glosses"))
                senses[lang]["form_of"] += bool(sense.get("form_of") or "form-of" in sense.get("tags", []))
                senses[lang]["alt_of"] += bool(sense.get("alt_of") or "alt-of" in sense.get("tags", []))
                senses[lang]["has_id_field"] += any(k in sense for k in ("id", "sense_id", "senseid"))
            if word in PROBES:
                tested[lang].append({"word": word, "line": number, "pos":row.get("pos"),
                    "senses":len(row.get("senses") or []), "etymology_number":row.get("etymology_number"),
                    "fields":sorted(key for key in KEYS if row.get(key))})
    comparisons = {}
    for lang in LANGS:
        in_both, materialized = set(), set()
        for file in sorted((v5 / "members" / lang).glob("*.json.gz")):
            with gzip.open(file, "rb") as stream:
                groups = json.load(stream)
            for members in groups.values():
                for row in members:
                    form = row["normalized"]
                    materialized.add(form)
                    if form in keys[lang]:
                        in_both.add(form)
        comparisons[lang] = {
            "distinct_input_graphical_forms": len(keys[lang]),
            "additional_input_rows_with_a_repeated_graphical_key": languages[lang]-len(keys[lang]),
            "input_graphical_forms_observed_in_v5": len(in_both),
            "input_rows_with_a_graphical_match": sum(keys[lang][word] for word in in_both),
            "distinct_v5_graphical_forms": len(materialized),
        }
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"sha256": digest, "compressed_bytes": path.stat().st_size,
            "totals": totals, "language_code_count":len(languages),
            "top_20_lang_codes": dict(languages.most_common(20)),
            "control_language_row_counts": {lang:languages[lang] for lang in LANGS},
            "fields": fields, "senses": senses, "pos": pos, "graphical_overlap": comparisons,
            "probes": tested, "use_scope":"Separate supplied snapshot. Form overlap does not measure historical import recall."}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("--v5",type=Path,default=Path("associativvordes/family-index-v5"))
    args=parser.parse_args()
    print(json.dumps(run(args.input,args.v5),ensure_ascii=False,indent=2,sort_keys=True))
