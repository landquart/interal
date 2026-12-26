"""Publish manually reviewed addresses and absolute, non-extrapolated INC bounds."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

from scan_inc_r12 import PIN

TOTAL = 54662045
PANELS = {
    "regular": "inc-r12-private.json",
    "focused": "inc-r12-focused-private.json",
    "expanded": "inc-r12-all-focused-private.json",
    "lexical": "inc-r12-lexical-private.json",
}


def run(audit_path):
    with zipfile.ZipFile(audit_path) as archive:
        exclusions = archive.read("logs/stage07_case_dispositions.tsv")
        drops = archive.read("logs/stage01_excluded_documents.tsv")
        proof = json.loads(archive.read("metadata/quality_report.json"))
        if proof["address_corrections"]["ledger_technical_roundtrip"]["documents"] != 1114756:
            raise ValueError("Wrong official INC document count")
    edited = {}
    for case in csv.DictReader(io.StringIO(exclusions.decode()),delimiter="\t"):
        edited.setdefault(case["doc"],[]).append((int(case["char_start"]),int(case["char_end"])))
    removed = {row["document_id"] for row in csv.DictReader(io.StringIO(drops.decode()),delimiter="\t")}
    results = {}
    for panel, searches in json.loads(Path("it-r12-decisions.json").read_bytes()).items():
        if not searches:
            continue
        data = json.loads(Path(PANELS[panel]).read_bytes())
        for lemma, indices in searches.items():
            addresses = results.setdefault(lemma,{})
            for index in indices:
                _, (doc, start, surface), sentence = data[lemma][index]
                if doc in removed or any(a < start+len(surface) and b > start for a,b in edited.get(doc,())):
                    continue
                context = sentence[max(0,start-60): start+len(surface)+80]
                addresses.setdefault(doc,([doc,start,surface],context))
    left = {}
    for word, addresses in sorted(results.items()):
        unique = {context: position for position,context in addresses.values()}
        locators = sorted(unique.values())
        n = len(locators)
        lower = n * 1_000_000 / TOTAL
        left[word] = {"addresses":locators,"confirmed_minimum":n,"lower_ipm":lower,"passes":lower >= 0.5}
    body = {"corpus": "INC", "corpus_tokens": TOTAL, "stage1_corpus_sha256": PIN,
            "stage7_case_sha256": hashlib.sha256(exclusions).hexdigest(),
            "stage1_exclusions_sha256": hashlib.sha256(drops).hexdigest(), "rows":left}
    Path("inc-r12-receipt.json").write_text(json.dumps(body,ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    run(sys.argv[1])
