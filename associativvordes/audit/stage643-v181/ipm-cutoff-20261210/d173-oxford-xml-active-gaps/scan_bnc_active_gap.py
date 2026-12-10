"""Audit Oxford XML for exact V181 bound English profiles missing a BNC upper.
Counts are native tags and document locators, not allocations to the locked source.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import file_digest
from html import unescape
import json
from pathlib import Path
import re
import sqlite3
import unicodedata
from zipfile import ZipFile

DB = "79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff"
EDITION = "5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5"
BNC = "en/bnc-clean2.lemmatized_spacy_ipm6.json"
DOC = re.compile(r"download/Texts/[^/]+/[^/]+/[^/]+\.xml\Z")
ATTR = re.compile(rb'([A-Za-z][A-Za-z0-9]*)="([^"]*)"')
RESIDUAL = ("stade", "fanac", "aftermarket", "mesostate", "fine", "effective")

def digest(path):
    with open(path, "rb") as src:
        return file_digest(src, "sha256").hexdigest()

def norm(term):
    return unicodedata.normalize("NFC", term.strip()).lower()

def scan(job):
    archive, paths, terms = job
    alternatives = b"|".join(map(re.escape, (w.encode() for w in terms)))
    tag = re.compile(rb'<w\b(?=[^>]*\bhw="(?:' + alternatives +
                     rb')"|[^>]*>\s*(?:' + alternatives +
                     rb')\s*</w>)([^>]*)>([^<]*)</w>', re.I)
    terms = set(terms)
    hits = defaultdict(Counter)
    docs = defaultdict(set)
    with ZipFile(archive) as edition:
        for path in paths:
            for attrs, raw in tag.findall(edition.read(path)):
                a = {key.decode(): unescape(val.decode()) for key, val in ATTR.findall(attrs)}
                head = norm(a.get("hw", ""))
                surface = norm(unescape(raw.decode()))
                group = (head, surface, a.get("pos", ""), a.get("c5", ""))
                for target in {head, surface} & terms:
                    hits[target][group] += 1
                    docs[target].add(Path(path).stem)
    return dict(hits), dict(docs)

def main(db, archive, out, workers):
    pins = {"v181_SQLite": digest(db), "oxford_BNC_XML_edition": digest(archive)}
    if pins != {"v181_SQLite": DB, "oxford_BNC_XML_edition": EDITION}:
        raise ValueError(f"Incorrect inputs: {pins}")
    with sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as conn:
        prof = conn.execute("""SELECT i.id, i.word, s.state, s.ipm_lower
            FROM ipm_lexeme i JOIN ipm_lexeme_source s ON s.lexeme_id=i.id
            WHERE s.source_id=? AND s.ipm_upper IS NULL
            AND EXISTS (SELECT 1 FROM membership m JOIN binding b ON b.membership_id=m.id
                        WHERE m.lexeme_id=i.id) ORDER BY i.id""", (BNC,)).fetchall()
    if len(prof) != 112:
        raise ValueError(f"Unexpected bound profile census: {len(prof)}")
    terms = tuple(sorted({norm(x[1]) for x in prof} | set(RESIDUAL)))
    with ZipFile(archive) as z:
        names = sorted(n for n in z.namelist() if DOC.fullmatch(n))
    if len(names) != 4049 or len(set(names)) != len(names):
        raise ValueError("Unexpected Oxford document inventory")
    counts = defaultdict(Counter)
    docs = defaultdict(set)
    jobs = [(archive, names[j:j+100], terms) for j in range(0, len(names), 100)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for per_count, per_doc in pool.map(scan, jobs):
            for word, c in per_count.items():
                counts[word].update(c)
            for word, d in per_doc.items():
                docs[word].update(d)
    terms_out = {}
    for w in terms:
        cw = counts[w]
        terms_out[w] = {
            "xml_head_tokens": sum(n for k,n in cw.items() if k[0] == w),
            "xml_spelling_tokens": sum(n for k,n in cw.items() if k[1] == w),
            "xml_document_ids": sorted(docs[w]),
            "rows_head_surface_pos_c5_count": [list(k)+[n] for k,n in sorted(cw.items())],
        }
    receipt = {
        "schema": "stage643-bnc-original-xml-active-unknown-comparison/1",
        "inputs_sha256": pins,
        "provider": "https://hdl.handle.net/20.500.14106/2554",
        "xml_documents": len(names), "existing_bound_profiles": len(prof),
        "profiles_with_native_tagged_head": sum(bool(terms_out[norm(w)]["xml_head_tokens"]) for _,w,*_ in prof),
        "profiles_with_native_exact_spelling": sum(bool(terms_out[norm(w)]["xml_spelling_tokens"]) for _,w,*_ in prof),
        "profiles": [dict(lexeme=l, spelling=w, state=s, locked_lower=f, xml_key=norm(w)) for l,w,s,f in prof],
        "terms": terms_out, "rank_or_frequency_writes": 0,
        "guard": "Oxford contextual tags are not the approved isolated-form pipeline. No token, POS or sense allocation, no zero or upper-bound transfer. No corpus passages reproduced.",
    }
    Path(out).write_text(json.dumps(receipt, sort_keys=True, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db")
    p.add_argument("archive")
    p.add_argument("out")
    p.add_argument("--workers", type=int, default=3)
    a = p.parse_args()
    main(a.db, a.archive, a.out, a.workers)
