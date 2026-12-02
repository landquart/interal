"""Experimental routing over the immutable 6.4 indexes and pinned sources."""

import bz2
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import sqlite3
import unicodedata
import zipfile

LANGUAGES = dict(zip(("deu", "eng", "esp", "fra", "ita", "rus"), ("de", "en", "es", "fr", "it", "ru")))
INPUT_PINS = {
    "base.sqlite": "dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1",
    "chain.sqlite": "dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce",
    "glemm.sqlite": "f68be30b6a2e7b0cec18287702c124f020b57c7c6688d8b9d56cf3934971bc1f",
    "frozen.jsonl.gz": "ead42bff3094f77529d55c0fab820ea92cd15b7cb5b248a99fbc00c2de19a3f6",
    "worklist.jsonl": "37c4712a9854e097321bb824427fca6550fe28c60aad91abd31c4ee2fcd5413a",
}
GLEMM_PIN = "192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40"
CONFIRMED_SQL = """
    SELECT m.id, m.decision_id, m.family_id, m.language, m.word, m.lexeme_id,
           m.sense_id, json_extract(m.payload, '$.archive_membership_id'), o.payload
    FROM owner_confirmed_membership m
    JOIN owner_decision o ON o.id = m.decision_id
    JOIN owner_entry e ON e.id = o.entry_id
    WHERE o.status = 'eligible'
      AND (o.family_id, e.language, e.word, e.lexeme_id, e.sense_id) =
          (m.family_id, m.language, m.word, m.lexeme_id, m.sense_id)
    ORDER BY m.id
"""


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_pin(path, expected):
    actual = digest(path)
    if actual != expected:
        raise ValueError(f"{path.name}: expected {expected}, got {actual}")


def open_snapshot(root):
    for name in ("base.sqlite", "chain.sqlite", "glemm.sqlite"):
        check_pin(root / name, INPUT_PINS[name])
    db = sqlite3.connect((root / "base.sqlite").resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    for name in ("chain", "glemm"):
        uri = (root / f"{name}.sqlite").resolve().as_uri() + "?mode=ro&immutable=1"
        db.execute(f"ATTACH DATABASE ? AS {name}", (uri,))
    return db


def confirmed_routes(db):
    """Expose existing decisions with the full lexical identity and its archive pointer."""
    rows = []
    fields = ("membership_id", "decision_id", "family", "language", "word", "lexeme_id",
              "sense_id", "archive_id")
    for *values, decision in db.execute(CONFIRMED_SQL):
        row = dict(zip(fields, values))
        policy = json.loads(decision)
        if policy.get("scientific_gold") or not row["sense_id"] or not row["lexeme_id"]:
            raise ValueError(f"Unexpected owner scope: {row['decision_id']}")
        rows.append(row)
    if len(rows) != db.execute("SELECT COUNT(*) FROM owner_confirmed_membership").fetchone()[0]:
        raise ValueError("Owner decisions and confirmed member identities diverge")
    return rows


def proposal_present(db, key):
    for table in ("proposal", "owner_proposal", "chain.delta", "glemm.delta"):
        if db.execute(f"SELECT 1 FROM {table} WHERE (query, language, word) = (?, ?, ?)", key).fetchone():
            return True
    return False


def dictionary_experiments(db):
    """Compare exact historical-link seeds and broader seed sets on retained derivations."""
    channels = json.loads(db.execute("SELECT value FROM meta WHERE key = 'channels'").fetchone()[0])
    nodes = {index: (lang, word) for index, lang, word in
             db.execute("SELECT id, language, word FROM chain.node")}
    children = defaultdict(list)
    for edge, parent, child in db.execute(
        "SELECT id, source, target FROM chain.edge WHERE kind = 'modern_derived' ORDER BY id"
    ):
        if nodes[parent][0] == nodes[child][0]:
            children[parent].append((child, edge))

    for name, anchor_channels in (
        ("dictionary_historical_anchor", ("historical_explicit_link",)),
        ("dictionary_multiple_anchors", ("historical_explicit_link", "paradigm_link",
                                        "native_graph", "dictionary_seed", "typed_link")),
    ):
        mask = sum(channels[channel] for channel in anchor_channels)
        seeds = defaultdict(set)
        for query, node in db.execute("""
            SELECT p.query, n.id FROM proposal p JOIN chain.node n USING (language, word)
            WHERE p.mask & ? != 0
        """, (mask,)):
            if node in children:
                seeds[query].add(node)

        results = {}
        for query, initial in sorted(seeds.items()):
            visited = {node: () for node in initial}
            pending = deque(sorted(initial))
            while pending:
                node = pending.popleft()
                for target, edge in children[node]:
                    if target in visited:
                        continue
                    visited[target] = (*visited[node], edge)
                    pending.append(target)
                    key = (query, *nodes[target])
                    if not proposal_present(db, key):
                        results[key] = {"edges": visited[target]}
        yield name, results


def glemm_experiments(db, path):
    """Compare a whole-source one-hop join using exact documentary anchors."""
    check_pin(path, GLEMM_PIN)
    bits = json.loads(db.execute("SELECT value FROM meta WHERE key = 'channels'").fetchone()[0])
    native, historical = bits["native_graph"], bits["historical_explicit_link"]
    corroborated = defaultdict(list)
    for query, language, word in db.execute(
        "SELECT query, language, word FROM proposal WHERE mask & ? = ?", (native | historical, native | historical)
    ):
        corroborated[language, word].append(query)
    results = {"glemm_corroborated_pairs": {}, "glemm_corroborated_definitions": {}}
    total = 0
    with zipfile.ZipFile(path) as archive:
        manifest = json.loads(archive.read("source-lock.json"))
        for artifact in sorted(manifest["artifacts"], key=lambda row: row["id"]):
            language = LANGUAGES[artifact["language"]]
            with archive.open(artifact["path"]) as data:
                if hashlib.file_digest(data, "sha256").hexdigest() != artifact["sha256"]:
                    raise ValueError(f"Corrupt GLeMM file: {artifact['id']}")
            name = {"glemm_defs": "glemm_corroborated_definitions",
                    "glemm_pairs": "glemm_corroborated_pairs"}[artifact["format"]]
            with archive.open(artifact["path"]) as compressed, bz2.BZ2File(compressed) as data:
                header = data.readline().rstrip(b"\r\n").split(b"\t")
                if header[:5] != [b"lemma1", b"cat1", b"lemma2", b"cat2", b"stem"]:
                    raise ValueError(f"Invalid GLeMM schema: {artifact['id']}")
                for line, raw in enumerate(data, 2):
                    total += 1
                    fields = raw.rstrip(b"\r\n").decode().split("\t")
                    if len(fields) != len(header):
                        raise ValueError(f"Invalid GLeMM line: {artifact['id']}:{line}")
                    left, right = (unicodedata.normalize("NFC", fields[i]) for i in (0, 2))
                    if not all((left, right, fields[4])) or left == right:
                        continue
                    for anchor, target in ((left, right), (right, left)):
                        for query in corroborated.get((language, anchor), ()):
                            key = (query, language, target)
                            if key not in results[name] and not proposal_present(db, key):
                                results[name][key] = {
                                    "anchor": anchor, "stem": fields[4], "source": artifact["id"],
                                    "line": line, "sha256": hashlib.sha256(raw).hexdigest(),
                                }
    if total != 2_802_615:
        raise ValueError(f"Incomplete GLeMM scan: {total}")
    return results, total
