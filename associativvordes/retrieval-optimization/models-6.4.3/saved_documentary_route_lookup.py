"""Look up only exact candidate provenance keys, with unchanged NFC/casefold semantics."""
from collections import defaultdict
import os
import unicodedata

ARCHIVE = "SELECT family,language,word FROM archival_diagnostic"
PROPOSAL = "SELECT query,language,word FROM proposal"
OVERLAY = "SELECT query,language,word FROM added_search_pair"
FF = "et11:family:"
EL = "et11:element:"

def norm(word):
    return unicodedata.normalize("NFC", word).casefold().strip()

def _normalize_query(query, global_tag):
    return query.replace(":element:", ":family:") if global_tag else query.replace(EL,FF)

def _inverse_family(family, global_tag):
    # Candidate rows can only have a complete exact family identity. For odd
    # future identities, fall back to the original unfiltered provenance join.
    if not family.startswith(FF) or ":" in family[len(FF):]:
        return None
    return (family, EL+family[len(FF):])

def collect_saved_routes(db, overlay, wanted, *, global_tag=False, serial=None):
    """Return original archived/proposal/post-overlay source labels for wanted normalized keys.

    Provenance is not model or membership evidence. No SQLite LOWER or LIKE:
    every selected raw word still passes the original Python transformation.
    """
    targets = defaultdict(set)
    for family, language, word in wanted:
        targets[family,language].add(word)
    out = defaultdict(set)
    if not targets:
        return out
    for family,lang,word in db.execute(ARCHIVE):
        w = norm(word)
        if w in targets.get((family,lang), ()):
            out[family,lang,w].add("archive")
    if serial is None:
        serial = os.environ.get("INTERAL643_SCAN_ALL_PROPOSAL_HISTORY") == "1"
    if serial or any(_inverse_family(f,global_tag) is None for f,_ in targets):
        for conn,sql,label in ((db,PROPOSAL,"previous_proposal"),(overlay,OVERLAY,"new_proposal")):
            for q,l,word in conn.execute(sql):
                f = _normalize_query(q,global_tag)
                if (f,l) in targets:
                    w = norm(word)
                    if w in targets[f,l]:out[f,l,w].add(label)
        return out
    for (f,l), words in sorted(targets.items()):
        for q in _inverse_family(f,global_tag):
            for conn,table,label in ((db,"proposal","previous_proposal"),(overlay,"added_search_pair","new_proposal")):
                for word, in conn.execute(f"SELECT word FROM {table} WHERE query=? AND language=?",(q,l)):
                    w = norm(word)
                    if w in words:out[f,l,w].add(label)
    return out
