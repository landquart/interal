#!/usr/bin/env python3
"""Verify source bytes and tabular inventories without importing membership labels."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import unicodedata
import zipfile


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.reader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)


def etymdb(root):
    directory = root / "data/split_etymdb"
    paths = {p.stem: p for p in directory.glob("*.csv")}
    ids, languages, form_classes = set(), Counter(), set()
    duplicates = Counter()
    per_lang_forms = defaultdict(Counter)
    blank_gloss = Counter()
    for row in rows(paths["etymdb_values"]):
        if len(row) < 5:
            duplicates["unparseable_value_row"] += 1
            continue
        sid, lang, discriminant, form = row[:4]
        if sid in ids:
            duplicates["duplicate_value_id"] += 1
        ids.add(sid)
        languages[lang] += 1
        if lang in {"en","de","fr","es","it","ru"}:
            key = (lang, unicodedata.normalize("NFC", form).lower())
            duplicates[f"repeated_graphical_keys_{lang}"] += key in form_classes
            form_classes.add(key)
            per_lang_forms[lang][discriminant] += 1
        if not any(row[4:]):
            blank_gloss[lang] += 1
    groups = {}
    group_flags = Counter()
    for group, *parents in rows(paths["etymdb_links_index"]):
        group_flags["group_rows"] += 1
        group_flags["repeated_group_id"] += group in groups
        group_flags["unresolved_parent_references"] += sum(parent not in ids for parent in parents)
        groups[group] = parents
    relations = Counter()
    link_flags = Counter()
    group_usage = set()
    for relation, child, parent in rows(paths["etymdb_links_info"]):
        relations[relation] += 1
        link_flags["unknown_child"] += child not in ids
        if parent.startswith("-"):
            link_flags["grouped_parent_links"] += 1
            link_flags["unknown_parent_group"] += parent not in groups
            group_usage.add(parent)
        else:
            link_flags["unknown_simple_parent"] += parent not in ids
    return {
        "commit": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
        "language_counts": languages, "blank_glosses": blank_gloss, "id_count": len(ids),
        "value_flags": duplicates, "control_language_discriminants": per_lang_forms,
        "relation_types": relations, "link_flags": link_flags, "group_flags": group_flags,
        "unused_parent_groups": len(groups.keys() - group_usage),
        "data_files": {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)}
                       for p in sorted([*paths.values(), root / "data/etymdb.csv"])},
    }


def vasmer(path):
    with zipfile.ZipFile(path) as archive:
        article = next(p for p in archive.namelist() if p.endswith("/articles.csv"))
        short = next(p for p in archive.namelist() if p.endswith("/abbreviations.csv"))
        flags, forms = Counter(), Counter()
        locators = []
        with archive.open(article) as raw:
            items = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8"), delimiter="\t")
            columns = items.fieldnames
            for number, row in enumerate(items, 2):
                flags["article_rows"] += 1
                form = row["word"]
                forms[form] += 1
                flags["forms_field_nonempty"] += bool(row["forms"])
                flags["origin_field_nonempty"] += bool(row["origin"])
                flags["pages_field_nonempty"] += bool(row["pages"])
                flags["multiple_analyses_for_identical_headword"] += forms[form] > 1
                if form == "лук":
                    locators.append({"record": number, "line_end": items.line_num, "pages": row["pages"]})
        abbreviations = 0
        with archive.open(short) as raw:
            rdr = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8"), delimiter="\t")
            for _ in rdr:
                abbreviations += 1
        return {"archive_sha256": sha(path), "revision_hint_from_archive": archive.comment.decode("utf-8", errors="replace"),
                "file_sha256": {p.rsplit("/", 1)[-1]: hashlib.sha256(archive.read(p)).hexdigest() for p in (article, short)},
                "fields": columns, "counts": flags, "abbreviation_rows": abbreviations,
                "distinct_headwords": len(forms), "luk_locators": locators,
                "explicit_license_file": any("license" in name.lower() for name in archive.namelist())}


def etalon(path):
    with zipfile.ZipFile(path) as archive:
        manifest = json.loads(archive.read("MANIFEST_SHA256.json"))
        mismatch = []
        for name, expected in manifest.items():
            with archive.open(name) as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    mismatch.append(name)
        with archive.open("source-snapshot/database.tar.xz") as data, tarfile.open(fileobj=data, mode="r|xz") as database:
            members = []
            kinds = Counter()
            planned = {"fac", "regul", "anim", "scrib", "son", "sonus", "island", "isle", "bank",
                       "pesca", "лук", "luk", "vere", "kovyj", "trans", "tion", "net", "forma", "angel"}
            matches = set()
            for member in database:
                if not member.isfile():
                    continue
                members.append({"name": member.name, "bytes": member.size})
                if member.name == "rebuilt/elements.jsonl":
                    for line in database.extractfile(member):
                        item = json.loads(line)
                        kinds[item["kind"]] += 1
                        form = item["form"].lower().strip("-")
                        if form in planned:
                            matches.add(form)
        return {"sha256": sha(path), "package_hashes_checked": len(manifest),
                "hash_mismatches": mismatch, "database_members": members,
                "element_kind_counts": kinds, "planned_element_form_matches": sorted(matches),
                "membership_or_decision_labels_accessed": False}


def family_evidence():
    root = Path("associativvordes/family-index-v5/families")
    types, bundles, direction = Counter(), Counter(), Counter()
    flags, sources = Counter(), Counter()
    for path in sorted(root.glob("*.json.gz")):
        with gzip.open(path, "rb") as stream:
            families = json.load(stream)
        for family in families.values():
            items = family.get("relation_evidence") or []
            if not items:
                flags["families_without_relation_evidence"] += 1
                continue
            flags["families_with_relation_evidence"] += 1
            flags["bundles_at_twenty_item_cap"] += len(items) == 20
            bundles[len(items)] += 1
            seen = set()
            for row in items:
                entry = json.dumps(row, sort_keys=True, ensure_ascii=False)
                flags["duplicate_evidence_rows_inside_family"] += entry in seen
                seen.add(entry)
                types[row.get("relationType", "missing")] += 1
                sources[row.get("sourceLang", "missing")] += 1
                direction[f'{row.get("language", "missing")}←{row.get("sourceLang", "missing")}'] += 1
                flags["has_wiktionary_native_record_id"] += any(key in row for key in ("record_id", "source_record_id", "sense_id"))
                flags["has_row_path_only"] += bool(row.get("path"))
    return {"flags": flags, "relation_level_types": types, "bundle_sizes": bundles,
            "source_language_codes": sources, "direction_by_stored_language": direction}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--etymdb", type=Path, required=True)
    parser.add_argument("--vasmer", type=Path, required=True)
    parser.add_argument("--etalon", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps({"etymdb": etymdb(args.etymdb), "vasmer": vasmer(args.vasmer),
                      "etalon": etalon(args.etalon), "v5_family_evidence": family_evidence()},
                     ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
