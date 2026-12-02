"""Recover directed candidate paths from explicitly typed dictionary templates."""

from collections import defaultdict, deque
import re
import unicodedata

from native import HISTORICAL, historical_key
from targeted import RELATIONS

# Source templates whose positional arguments identify the lexical base.
BASE_SLOTS = {"affix": (), "af": (), "compound": (), "suffix": (2,),
              "prefix": (3,), "back-form": (2,)}
LANGUAGE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
TITLE = re.compile(r"[^][{}<>|#:;\x00-\x1f]+")
CAPTURED = {"en", "de", "es", "fr", "it", "ru"}


def source_key(language, word):
    if language in HISTORICAL:
        return historical_key(language, word)
    return language, unicodedata.normalize("NFC", word)


def operands(template, language, composed):
    name, args = template.get("name"), template.get("args")
    if not isinstance(args, dict) or args.get("1") != language:
        return
    if name in RELATIONS:
        yield name, args.get("2"), args.get("3")
        return
    if name == "ety":
        relation = args.get("2", "").removeprefix(":")
        if not args.get("2", "").startswith(":") or relation not in RELATIONS or args.get("4"):
            return
        donor, sep, word = args.get("3", "").partition(":")
        if sep:
            yield f"ety:{relation}", donor, word
        return
    if composed and name in BASE_SLOTS:
        slots = BASE_SLOTS[name] or sorted(int(k) for k in args if k.isdecimal() and int(k) >= 2)
        for slot in slots:
            yield name, args.get(f"lang{slot-1}", language), args.get(str(slot))


def extract(records, composed=False):
    for record in records:
        if record["status"] != "captured":
            continue
        language, word = record["language"], record["word"]
        if language not in CAPTURED:
            continue
        target = source_key(language, word)
        for witness in record["articles"]:
            article = witness["article"]
            if (article["lang_code"], article["word"]) != (language, word):
                raise ValueError(f"Dictionary article does not match request: {record['raw_url']}")
            for slot, template in enumerate(article.get("etymology_templates", ())):
                for relation, donor, title in operands(template, language, composed):
                    if not (donor and LANGUAGE.fullmatch(donor) and title and TITLE.fullmatch(title)):
                        continue
                    if title.startswith(("-", "*")) or title.endswith("-") or title != title.strip():
                        continue
                    source = source_key(donor, title)
                    if source == target:
                        continue
                    yield {
                        "source": source, "target": target, "display_source": title,
                        "relation": relation, "slot": slot, "url": record["raw_url"],
                        "edition": record["edition"], "line": witness["line"],
                        "sha256": witness["raw_sha256"], "pos": article["pos"],
                    }


def routes(anchors, edges):
    """Propagate within each source edition, retaining the exact terminal article."""
    graphs = defaultdict(lambda: defaultdict(list))
    for edge in edges:
        graphs[edge["edition"]][edge["source"]].append(edge)
    found = defaultdict(list)
    for graph in graphs.values():
        for query, source, node in anchors:
            pending = deque([(source, ())])
            visited = {source}
            while pending:
                current, path = pending.popleft()
                for edge in graph[current]:
                    head = edge["target"]
                    extension = (*path, edge)
                    found[query, *head].append({"anchor_node": node, "edges": extension})
                    if head not in visited:
                        visited.add(head)
                        pending.append((head, extension))
    return dict(found)


def chain_anchors(db):
    return [
        (query, (language, word), node)
        for query, node, language, word in db.execute("""
            SELECT w.query, n.id, n.language, n.word
            FROM chain.witness w JOIN chain.node n ON n.id = w.node
            WHERE n.language IN ('la', 'grc')
            ORDER BY w.query, w.depth, n.id
        """)
    ]
