"""Count native relation fields in the locked Wiktextract and EtymDB snapshots."""
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT.parent / "lexical-identity-stage-4.2/corpus-lock.json").read_text())


def check(path, spec):
    with path.open("rb") as stream:
        if path.stat().st_size != spec["bytes"] or hashlib.file_digest(stream, "sha256").hexdigest() != spec["sha256"]:
            raise ValueError(f"Source lock mismatch: {path}")


def census(wiktextract, relations):
    wiki_lock = LOCK["wiktextract"]
    check(wiktextract, wiki_lock["files"]["raw-wiktextract-data.jsonl.gz"])
    counters = {language: Counter() for language in wiki_lock["expectedControl"]}
    templates = {language: Counter() for language in counters}
    physical = 0
    with gzip.open(wiktextract, "rt", encoding="utf-8") as stream:
        for physical, line in enumerate(stream, 1):
            row = json.loads(line)
            language = row.get("lang_code")
            if language not in counters:
                continue
            c = counters[language]
            c["articles"] += 1
            c["etymologyTextOrLinks"] += int(any(k in row for k in ("etymology_text", "etymology_texts", "etymology_links")))
            c["derived"] += len(row.get("derived", []))
            c["forms"] += len(row.get("forms", []))
            ts = row.get("etymology_templates", [])
            c["templates"] += len(ts)
            templates[language].update(str(t.get("name")) for t in ts)
            for sense in row.get("senses", []):
                c["form_of"] += len(sense.get("form_of", []))
                c["alt_of"] += len(sense.get("alt_of", []))
    assert physical == wiki_lock["expectedPhysical"]
    assert {language: c["articles"] for language, c in counters.items()} == wiki_lock["expectedControl"]
    etym_lock = LOCK["etymdb"]
    check(relations, etym_lock["files"]["etymdb_links_info.csv"])
    with relations.open(encoding="utf-8", newline="") as stream:
        types = Counter(row[0] for row in csv.reader(stream, delimiter="\t"))
    assert sum(types.values()) == etym_lock["expectedRelations"]
    return {"wikiPhysicalRows":physical,"wikiByLanguage":counters,"wikiTemplatesByLanguage":templates,"etymdbTypes":types,
            "archiveSHA256":wiki_lock["files"]["raw-wiktextract-data.jsonl.gz"]["sha256"],
            "etymdbRelationSHA256":etym_lock["files"]["etymdb_links_info.csv"]["sha256"]}


if __name__ == "__main__":
    print(json.dumps(census(*map(Path, sys.argv[1:])), ensure_ascii=False, indent=2, sort_keys=True))
