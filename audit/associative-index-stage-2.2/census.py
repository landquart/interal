#!/usr/bin/env python3
"""Audit the complete v5 projection. Flags describe stored data, not linguistic labels."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random
import unicodedata

LANGUAGES = ("en", "de", "fr", "es", "it", "ru")
ROOT = Path("associativvordes/family-index-v5")
CONTROLS = {
    "en": {"island", "isle", "animation", "animator", "regulation", "regulationism", "son", "sonnet", "scripture"},
    "de": {"bank", "altern", "alter", "rektifizieren", "purifizieren", "regulär", "bankrott"},
    "fr": {"son", "sonnet", "règlement", "régulation", "pêche", "écrire"},
    "es": {"son", "reja", "regla", "reglamentar", "escribir", "escrito", "banco"},
    "it": {"pesca", "pescare", "pesco", "scrivere", "scritto", "regola"},
    "ru": {"лук", "луковый", "лучник", "сон", "сын", "регуляция", "звук"},
}
SENSE_KEYS = {"sense", "sense_id", "sense_ids", "sense_refs", "senses", "gloss", "definition"}
LOCATOR_KEYS = {"locator", "raw_locator", "source_record_id", "dictionary_id", "sense_id", "source_revision_ref"}
INFERRED = {"surface_identity", "compound_morphology", "morphological_parse", "verified_seed_alias"}


def load(kind, bucket):
    path = ROOT / kind / f"{bucket}.json.gz"
    with gzip.open(path, "rb") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(path)
    return value


def label_count(n):
    return "zero" if not n else "one" if n == 1 else "2-9" if n < 10 else "10-99" if n < 100 else "100+"


def frequency_band(value):
    return "unknown" if not isinstance(value, (int, float)) else "zero" if value == 0 else "low_0_25" if value < 25 else "mid_25_60" if value < 60 else "high_60_100"


def inspect_word(row, language, totals):
    totals.update(row.keys())
    word = row.get("word", "")
    normalized = row.get("normalized", "")
    flags = {"membership"}
    if not word or not normalized:
        flags.add("empty_lexical_field")
    if word != unicodedata.normalize("NFC", word):
        flags.add("original_form_not_nfc")
    if word != normalized:
        flags.add("original_differs_from_normalized")
    if normalized != unicodedata.normalize("NFC", word.strip().lower()):
        flags.add("normalized_not_nfc_lower_original")
    if any(c.isdecimal() for c in word):
        flags.add("contains_digit")
    if any(c.isspace() for c in word):
        flags.add("contains_space")
    if language == "ru" and not any("А" <= c.upper() <= "Я" or c.upper() == "Ё" for c in word):
        flags.add("ru_without_russian_letters")
    if SENSE_KEYS.intersection(row):
        flags.add("has_sense_field")
    if not row.get("lemma_id"):
        flags.add("missing_lemma_id")
    lem = row.get("lemma_id")
    if lem and normalized:
        expected = hashlib.sha256(f"{language}\0{normalized.lower()}".encode()).hexdigest()[:20]
        if lem != f"lemma:{expected}":
            flags.add("id_not_expected_graphical_id")
    if not row.get("sources"):
        flags.add("no_frequency_sources")
    if not row.get("components"):
        flags.add("no_component")
    return flags


def scan(bucket_count):
    rng = random.Random(20261130)
    lexical, flags, evidence, combinations, components = [defaultdict(Counter) for _ in range(5)]
    source_family_sizes, source_family_language_counts = defaultdict(Counter), defaultdict(Counter)
    family_source, family_fields, relation_types = Counter(), Counter(), Counter()
    family_anomalies, raw_keys = Counter(), Counter()
    sample_seen, sample = Counter(), {}
    targets = defaultdict(lambda: defaultdict(list))
    quality = defaultdict(Counter)
    aliases = Counter()

    for number in range(bucket_count):
        bucket = f"{number:02x}"
        families = load("families", bucket)
        alias_rows = load("aliases", bucket)
        members = {lang: load(f"members/{lang}", bucket) for lang in LANGUAGES}
        for family_ids in alias_rows.values():
            aliases["keys"] += 1
            aliases["targets"] += len(family_ids)
            aliases["duplicate_targets"] += len(family_ids) - len(set(family_ids))
        for lang, rows in members.items():
            family_anomalies["orphan_member_groups"] += len(rows.keys() - families.keys())
            for fid, group in rows.items():
                ids = [r.get("lemma_id") for r in group]
                flags[lang]["duplicate_lemma_id_inside_family"] += len(ids) - len(set(ids))
        for fid, family in families.items():
            source = family.get("source") or "unknown"
            family_source[source] += 1
            family_fields.update(family.keys())
            relation_types.update(family.get("relation_types") or [])
            stored_support = family.get("language_support") or {}
            counts = {lang: len(members[lang].get(fid, [])) for lang in LANGUAGES}
            total = sum(counts.values())
            language_count = sum(n > 0 for n in counts.values())
            source_family_sizes[source][label_count(total)] += 1
            source_family_language_counts[source][str(language_count)] += 1
            if family.get("support") != total:
                family_anomalies["support_mismatch"] += 1
            if any(stored_support.get(lang, 0) != count for lang, count in counts.items()):
                family_anomalies["language_support_mismatch"] += 1
            if len(set(family.get("aliases", []))) != len(family.get("aliases", [])):
                family_anomalies["duplicate_alias_inside_family"] += 1
            for lang, count in counts.items():
                for row in members[lang].get(fid, []):
                    row_flags = inspect_word(row, lang, lexical[lang])
                    q = (row.get("corpus_quality") or {}).get("status", "missing")
                    quality[lang][q] += 1
                    types = set()
                    explicit_locator = False
                    for component in row.get("components") or []:
                        components[lang].update(component.keys())
                        for item in component.get("evidence") or []:
                            typ = item.get("type", "missing")
                            evidence[lang][typ] += 1
                            types.add(typ)
                            explicit_locator |= bool(LOCATOR_KEYS.intersection(item))
                            raw_keys.update(item.keys())
                    if not types:
                        row_flags.add("no_component_evidence")
                    if types and types <= INFERRED:
                        row_flags.add("only_inferred_component_types")
                    if explicit_locator:
                        row_flags.add("has_explicit_source_record_locator")
                    flags[lang].update(row_flags)
                    combinations[lang]["+".join(sorted(types)) or "none"] += 1
                    key = "|".join((lang, source, label_count(total),
                                    "single_language" if language_count == 1 else "multi_language",
                                    frequency_band(row.get("frequency_score"))))
                    sample_seen[key] += 1
                    normalized = row.get("normalized", "")
                    track = normalized in CONTROLS[lang]
                    take = rng.randrange(sample_seen[key]) == 0
                    if track or take:
                        selected = {
                            "family_id": fid, "canonical": family.get("canonical"), "family_source": source,
                            "total_memberships": total, "languages": language_count,
                            "family_aliases": family.get("aliases", [])[:20],
                            "word": row.get("word"), "lemma_id": row.get("lemma_id"),
                            "frequency_score": row.get("frequency_score"),
                            "evidence_types": sorted(types), "corpus_quality": q,
                            "components": row.get("components") or [],
                        }
                        if track:
                            targets[lang][normalized].append(selected)
                        if take:
                            sample[key] = selected
    return {
        "buckets_per_collection": bucket_count, "family_sources": family_source,
        "family_size_bands_by_source": source_family_sizes,
        "language_counts_by_family_source": source_family_language_counts,
        "family_fields": family_fields, "family_relation_labels": relation_types,
        "technical_family_anomalies": family_anomalies, "alias_counts": aliases,
        "member_fields_by_language": lexical, "member_flags_by_language": flags,
        "quality_status_by_language": quality, "component_fields_by_language": components,
        "evidence_fields": raw_keys, "evidence_types_by_language": evidence,
        "member_evidence_groups_by_language": combinations,
        "stratum_sizes": sample_seen,
    }, {"stratified": sample, "prespecified_diagnostic_word_lookup": targets}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--buckets", type=int, default=256)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not 1 <= args.buckets <= 256:
        parser.error("--buckets must be 1..256")
    counts, samples = scan(args.buckets)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in (("census.json", counts), ("diagnostics.json", samples)):
        (args.output / name).write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
