"""Private context nomination from the frozen EMC Stage 1. Input: decompressed JSONL on stdin."""
from collections import defaultdict
import hashlib
import json
import re
import sys
from en_docmask import clean

FORMS = {
    "abolish": r"abolish(?:es|ed|ing)?",
    "punish": r"punish(?:es|ed|ing)?",
    "define": r"defin(?:e|es|ed|ing)",
    "invest": r"invest(?:s|ed|ing)?",
    "invite": r"invit(?:e|es|ed|ing)",
}
WORDS = re.compile(r"(?<![\w’'-])(?:" + "|".join(f"(?P<{key}>{form})" for key,form in FORMS.items()) + r")(?![\w’'-])", re.I)
if sys.argv[1:] == ["--focused-define"]:
    WORDS = re.compile(
        r"(?<![\w’'-])(?P<define>defin(?:e|es|ed|ing))(?=.{0,65}\b(?:term|word|phrase|expression)\b|\s+as\b)",
        re.I,
    )
elif sys.argv[1:]:
    raise SystemExit("usage: scan_r10.py [--focused-define]")
GENRES = {"blog", "conversation", "speech", "forum", "encyclopedia", "journalism"}

panels = defaultdict(dict)
for line in sys.stdin:
    row = json.loads(line)
    if row["genre"] not in GENRES or not WORDS.search(row["text"]):
        continue
    cleaned, _, error = clean(row)
    if error or cleaned != row["text"]:
        continue
    identity = str(row["id"])
    for match in WORDS.finditer(cleaned):
        lemma = match.lastgroup
        panel = panels[lemma]
        if identity in panel:
            continue
        start = match.start()
        locator = [row["genre"], identity, start]
        rank = hashlib.sha256(json.dumps(locator,separators=(",",":")).encode()).hexdigest()
        panel[identity] = [rank, locator, cleaned[max(0,start-85):match.end()+100]]
print(json.dumps({lemma: sorted(rows.values())[:150] for lemma,rows in panels.items()},ensure_ascii=False))
