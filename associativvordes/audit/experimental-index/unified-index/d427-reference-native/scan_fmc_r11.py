"""Nominate private contexts from Stage4 blocks whose hashes match the final owner ledger."""
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

import zstandard

VERBS = {"abolir", "punir", "définir", "investir", "inviter"}
NEEDLES = tuple(f'"{word}","{pos}"'.encode() for word in VERBS for pos in ("VERB", "AUX"))
LEDGER_SHA = "569d70a32d245a75b995ef7a49e1f56b049e87f1ef2f466d29ad61039ed48cd3"


def extract(archives, recovery):
    with zipfile.ZipFile(recovery) as source:
        manifest = source.read("canonical/span-audit-manifest.jsonl")
    if hashlib.sha256(manifest).hexdigest() != LEDGER_SHA:
        raise ValueError("Wrong official owner ledger")
    blocks = {row["block"]: row["block_sha256"] for row in map(json.loads,manifest.splitlines())}
    context = {lemma: {} for lemma in VERBS}
    checked = {}
    for archive in archives:
        with zipfile.ZipFile(archive) as source:
            for name in sorted(source.namelist()):
                if not name.startswith("blk-") or not name.endswith(".jsonl.zst"):
                    continue
                number = int(name[4:9])
                raw = source.read(name)
                sha = hashlib.sha256(raw).hexdigest()
                if sha != blocks[number]:
                    raise ValueError(f"Hash mismatch in {name}")
                checked[number] = sha
                for line in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(raw)):
                    if not any(needle in line for needle in NEEDLES):
                        continue
                    row = json.loads(line)
                    for chunk in row[6]:
                        matches = [token for span in chunk for token in span[2]]
                        words = [token[0] for token in matches]
                        for index, (_,lemma,pos,_,start,_) in enumerate(matches):
                            if lemma not in VERBS or pos not in ("VERB","AUX") or start is None:
                                continue
                            context[lemma].setdefault(row[1],[[number,row[0],row[1],start]," ".join(words[max(0,index-12):index+14])])
    return {"blocks":checked,"contexts": {k: list(v.values()) for k,v in sorted(context.items())}}


if __name__ == "__main__":
    print(json.dumps(extract(sys.argv[2:], sys.argv[1]),ensure_ascii=False))
