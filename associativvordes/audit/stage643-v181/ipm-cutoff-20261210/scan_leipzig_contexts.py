"""Read-only scoped Leipzig replay using both native word and sentence indexes."""
import argparse
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

STEM = "deu_mixed-typical_2011_1M"
ARCHIVE = "ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505"
LIST = "ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a"
FORMS = {
    "Archäologe": ["Archäologe", "Archäologen"],
    "Lokalpolitiker": ["Lokalpolitiker", "Lokalpolitikern", "Lokalpolitikers"],
    "Schrifttype": ["Schrifttype", "Schrifttypen"],
    "Staatsferne": ["Staatsferne"],
    "Präposition": ["Präposition", "Präpositionen"],
    "extraordinär": ["extraordinär" + x for x in ("", "e", "em", "en", "er", "es")],
    "ordinär": ["ordinär" + x for x in ("", "e", "em", "en", "er", "es")],
    "Aktivator": ["Aktivator", "Aktivatoren", "Aktivators"],
    "Mirakelfrucht": ["Mirakelfrucht", "Mirakelfrüchte", "Mirakelfrüchten"],
    "Absolutzahlung": ["Absolutzahlung", "Absolutzahlungen"],
    "kontextsensitiv": ["kontextsensitiv" + x for x in ("", "e", "em", "en", "er", "es", "ere", "erer", "erem", "eren", "eres", "st", "ste", "ster", "stem", "sten", "stes")],
}


def scan(archive, approved):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != ARCHIVE:
            raise ValueError("Wrong official Leipzig archive")
    payload = approved.read_bytes()
    if hashlib.sha256(payload).hexdigest() != LIST:
        raise ValueError("Wrong approved project output")
    ipm = {w: value for row in json.loads(payload).values() for w, value in row.items()}
    tags = {w.lower(): k for k, forms in FORMS.items() for w in forms}
    rows, inv, sentences = {}, defaultdict(lambda: defaultdict(list)), {}
    with tarfile.open(archive, "r:gz") as source:
        def lines(member):
            f = source.extractfile(f"{STEM}/{STEM}-{member}.txt")
            if f is None:
                raise ValueError(f"Missing native table: {member}")
            return io.TextIOWrapper(f, encoding="utf-8")
        with lines("words") as f:
            for line in f:
                wid, word, count = line.rstrip("\n").split("\t")
                if word.lower() in tags:
                    rows[int(wid)] = (word, int(count))
        with lines("inv_w") as f:
            for line in f:
                wid, sid, position = map(int, line.split("\t"))
                if wid in rows:
                    inv[wid][sid].append(position)
        sids = {i for counts in inv.values() for i in counts}
        if not sids:
            raise ValueError("No matching official sentence index rows")
        with lines("sentences") as f:
            for line in f:
                sid, sentence = line.rstrip("\n").split("\t", 1)
                if int(sid) in sids:
                    sentences[int(sid)] = sentence
    if sentences.keys() != sids:
        raise ValueError("Native sentence foreign key mismatch")
    results = {k: [] for k in FORMS}
    for wid, (word, count) in sorted(rows.items()):
        entries = [[sid, sorted(pos)] for sid, pos in sorted(inv[wid].items())]
        rx = re.compile(r"(?<![^\W\d_])" + re.escape(word) + r"(?![^\W\d_])")
        if sum(len(pos) for pos in inv[wid].values()) != count:
            raise ValueError(f"Native counts disagree for word ID {wid}")
        if any(len(pos) != len(set(pos)) or len(rx.findall(sentences[sid])) < len(pos)
               for sid, pos in entries):
            raise ValueError(f"Native context fails to contain exact word {word}")
        results[tags[word.lower()]].append({
            "word_id": wid, "form": word, "corpus_count": count,
            "sentence_ids_and_native_positions": entries, "existing_lowercase_form_ipm": ipm.get(word.lower()),
        })
    return {
        "source": STEM, "archive_sha256": ARCHIVE, "approved_sha256": LIST,
        "scope": "listed standard inflections only; compound and all-lemma coverage not asserted",
        "scope_frequency_written": False, "zero_imputed": False,
        "results": {k: {"rows": v, "approved_lowercase_head_ipm": ipm.get(k.lower()),
                        "forms": FORMS[k], "sum_native_form_counts": sum(x["corpus_count"] for x in v)}
                    for k, v in results.items()},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("approved", type=Path)
    a = p.parse_args()
    print(json.dumps(scan(a.archive, a.approved), ensure_ascii=False, sort_keys=True))
