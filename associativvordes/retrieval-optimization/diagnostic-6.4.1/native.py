"""Cross-source joins from attested historical headwords into pinned EtymDB IDs."""

from collections import defaultdict, deque
import hashlib
from pathlib import Path
import sys
import unicodedata
import zipfile

from retrieval import LANGUAGES, proposal_present

sys.path.append(str(Path(__file__).resolve().parent.parent / "chain-model-6.4"))
from chain_search import key as historical_key

PINS = {
    "etymdb_values.csv": "cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54",
    "etymdb_links_index.csv": "eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d",
    "etymdb_links_info.csv": "d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10",
}
HISTORICAL = {"la", "grc"}
RELATIONS = {"inh", "bor", "der", "der(p)", "der(s)", "cmpd+bor"}


def source_name(archive, name):
    matches = [path for path in archive.namelist() if path.rsplit("/", 1)[-1] == name]
    if len(matches) != 1:
        raise ValueError(f"Expected one EtymDB source named {name}")
    with archive.open(matches[0]) as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PINS[name]:
            raise ValueError(f"EtymDB source pin failed: {name}")
    return matches[0]


def source_fields(archive, path):
    with archive.open(path) as stream:
        for line, raw in enumerate(stream, 1):
            yield line, raw.rstrip(b"\r\n").decode().split("\t")


def native_experiments(db, path):
    """Compare direct seed matches and historical witness expansion, with no reference input."""
    anchors = defaultdict(list)
    for query, node, lang, word, depth in db.execute("""
        SELECT w.query, n.id, n.language, n.word, w.depth
        FROM chain.witness w JOIN chain.node n ON n.id = w.node
        WHERE n.language IN ('la', 'grc')
        ORDER BY w.query, n.id
    """):
        anchors[lang, word].append((query, node, depth))
    children = defaultdict(list)
    formats = {}
    seeds = defaultdict(dict)
    with zipfile.ZipFile(path) as archive:
        files = {name: source_name(archive, name) for name in PINS}
        groups = {}
        for _, fields in source_fields(archive, files["etymdb_links_index.csv"]):
            group, *nodes = map(int, fields)
            groups[group] = nodes
        active = set()
        for line, (relation, child, parent) in source_fields(archive, files["etymdb_links_info.csv"]):
            if relation not in RELATIONS:
                continue
            child, parent = int(child), int(parent)
            for origin in groups.get(parent, (parent,)):
                children[origin].append((child, line, relation))
                active.update((origin, child))
        for line, fields in source_fields(archive, files["etymdb_values.csv"]):
            source_id, language, _, word, *_ = fields
            source_id = int(source_id)
            if source_id not in active:
                continue
            spelling = unicodedata.normalize("NFC", word)
            formats[source_id] = (language, spelling, line)
            if language in HISTORICAL and source_id in children:
                for query, chain_node, depth in anchors.get(historical_key(language, spelling), ()):
                    seeds[query][source_id] = (chain_node, depth)

    def evaluate(allow_intermediate):
        found = {}
        for query, routes in sorted(seeds.items()):
            # A node ID remains separate even when full normalized headwords coincide.
            witnesses = {
                node: (node, chain_node, ())
                for node, (chain_node, depth) in sorted(routes.items())
                if allow_intermediate or depth == 0
            }
            pending = deque(witnesses)
            while pending:
                node = pending.popleft()
                initial, anchor, trail = witnesses[node]
                for child, line, relation in children.get(node, ()):
                    if child in witnesses or child not in formats:
                        continue
                    witnesses[child] = (initial, anchor, (*trail, (node, child, line, relation)))
                    pending.append(child)
                    language, word, value_line = formats[child]
                    result_key = (query, language, word)
                    if language in LANGUAGES.values() and result_key not in found and not proposal_present(db, result_key):
                        found[result_key] = {
                            "chain_anchor_node": anchor, "native_anchor": initial,
                            "native_anchor_value_line": formats[initial][2],
                            "native_value_line": value_line, "native_edges": witnesses[child][2],
                        }
        return found

    return {
        "native_direct_historical_anchors": evaluate(False),
        "native_linked_historical_anchors": evaluate(True),
    }
