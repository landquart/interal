"""Reconcile supplementary dictionary records pinned by the previous batch review."""

from collections import defaultdict
import gzip
import json
import unicodedata

from native import HISTORICAL, historical_key
from retrieval import check_pin

RELATIONS = {"bor", "bor+", "lbor", "inh", "inh+", "der", "der+"}
BASE_PIN = "6e18dcf8ddb573dd2e96ce68f63a4b08bb09300958fec990759a1c8cb7d58ea1"


def dictionary_records(path, pin):
    check_pin(path, pin)
    opened = gzip.open if path.suffix == ".gz" else open
    with opened(path, "rt", encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def locate_articles(db, records):
    anchors = defaultdict(list)
    for query, node, language, word in db.execute("""
        SELECT w.query, n.id, n.language, n.word
        FROM chain.witness w JOIN chain.node n ON n.id = w.node
        WHERE n.language IN ('la', 'grc')
        ORDER BY w.query, n.id
    """):
        anchors[language, word].append((query, node))

    result = defaultdict(list)
    for record in records:
        if record["status"] != "captured":
            continue
        language, word = record["language"], record["word"]
        for witness in record["articles"]:
            article = witness["article"]
            if (article["lang_code"], article["word"]) != (language, word):
                raise ValueError(f"Dictionary article does not match request: {record['raw_url']}")
            templates = []
            for slot, template in enumerate(article.get("etymology_templates", ())):
                name, args = template.get("name"), template.get("args", {})
                donor, title = args.get("2"), args.get("3")
                if name not in RELATIONS or args.get("1") != language or donor not in HISTORICAL or not title:
                    continue
                for query, node in anchors.get(historical_key(donor, title), ()):
                    templates.append((query, node, slot, name, donor, title))
            result[language, word].append({
                "edition": record["edition"], "dump_date": record["dump_date"],
                "extracted": record["extracted"], "raw_url": record["raw_url"],
                "line": witness["line"], "sha256": witness["raw_sha256"],
                "pos": article["pos"], "has_etymology": bool(article.get("etymology_text")
                                                            or article.get("etymology_texts")),
                "templates": templates,
                "glosses": [g for sense in article.get("senses", ()) for g in sense.get("glosses", ())],
            })
    return result


def normalized_reading(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def relevant_articles(row, witnesses, pos, gloss):
    for article in witnesses:
        # The same headword in another edition does not identify this sense.
        exact_reading = bool(gloss and pos == article["pos"] and any(
            normalized_reading(gloss) == normalized_reading(candidate) for candidate in article["glosses"]
        ))
        matches = [list(template[1:]) for template in article["templates"] if template[0] == row["query"]]
        entry = {key: value for key, value in article.items() if key not in {"glosses", "templates"}}
        yield dict(entry, exact_reading=exact_reading, historical_anchor_matches=matches)
