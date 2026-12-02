"""Extract independently documented, unambiguous full-form Latin donor edges.

A bare full word in the entry-level TEI etymology field is evidence;
glosses, abbreviated forms, notes, sense-level and compound prose are not.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re
from unicodedata import name, normalize

PIN = "933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
SOURCE = ("https://raw.githubusercontent.com/PerseusDL/lexica/"
          "1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng2.xml")
ENTRY = re.compile(rb"<entryFree\b([^>]*)>(.*?)</entryFree>", re.S)
ID = re.compile(rb'\bid="([^"]+)"')
ORTH = re.compile(rb'<orth lang="la" extent="full">([^<]+)</orth>')
ETY = re.compile(rb"<etym>([^<]+)</etym>")
SENSE = re.compile(rb"<sense\b")


def latin(raw):
    word = raw.decode("utf-8").strip()
    if not word.isalpha() or any("LATIN" not in name(c, "") for c in word):
        return None
    return "la", "".join(c for c in normalize("NFD",word.casefold()) if c.isascii() and c.isalpha()).replace("j","i").replace("v","u")




def scan(xml):
    # Frame the source's closed entryFree elements, not the external DTD.
    # Require exact source hash, complete head census and unique entry IDs.
    heads, edges = defaultdict(set), defaultdict(dict)
    matches = list(ENTRY.finditer(xml))
    if len(matches) != len(re.findall(rb"<entryFree\b", xml)):
        raise ValueError("Incomplete Lewis & Short entry framing")
    ids=set()
    for m in matches:
        i = ID.search(m[1])
        if i is None or i[1] in ids:
            raise ValueError("Missing or repeated Perseus entry ID")
        ids.add(i[1])
        header=SENSE.split(m[2],maxsplit=1)[0]
        surface=ORTH.search(header)
        if surface is None or (head:=latin(surface[1])) is None:
            continue
        heads[head].add(i[1])
        tags=ETY.findall(header)
        if len(tags)!=1 or header.count(b"<etym>")!=1:
            continue
        root=latin(tags[0])
        if root is not None and head!=root:
            edges[head][i[1]]=(root,sha256(m[0]).hexdigest(),surface[1].decode(),tags[0].decode())
    return heads, edges, len(matches)


def historical_bridges(path: Path, anchors):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=PIN:
        raise ValueError("Lewis & Short pin mismatch")
    heads,edges,n=scan(data)
    if n!=51645:
        raise ValueError(f"Unexpected Lewis & Short entry census: {n}")
    out={}
    for head, members in heads.items():
        if len(members)!=1:continue
        i=next(iter(members))
        edge=edges[head].get(i)
        if not edge:continue
        root, digest, surface, etym=edge
        if len(heads.get(root, ()))!=1 or root not in anchors:continue
        out[head]=[{"query":q,"source":"Lewis & Short / PerseusDL","pin":PIN,"url":SOURCE,
                    "entry_id":i.decode(),"entry_sha256":digest,"historical_word":list(head),
                    "anchor":list(root),"surface":surface,"etymology_field":etym,
                    "relation":"bare Latin etymology head in entry header"}
                   for q in sorted({s["query"] for s in anchors[root]})]
    return out,n
