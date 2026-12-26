"""Write project receipts, leaving source contexts in the private working files."""
import json
from pathlib import Path

SCOPE = {
    "abolir": "02427334-v", "punir": "02499629-v", "définir": "00957378-v",
    "investir": "02271137-v", "inviter": "01063695-v",
}
PANELS = {
    "all": "fmc-r11-final-private.json", "tail145": "fmc-r11-all-private.json",
    "tail17": "fmc-r11-private.json", "extra": "fmc-r11-extra-private.json",
    "first64": "fmc-r11-first64-private.json",
}
TOTAL = 49652906
REMOVED = 3


def build():
    directions = json.loads(Path("fmc-decisions.json").read_bytes())
    proofs = {word: {} for word in SCOPE}
    blocks = {}
    for panel, source in PANELS.items():
        local = json.loads(Path(source).read_bytes())
        blocks.update(local["blocks"])
        for word, indices in directions[panel].items():
            for i in indices:
                locator, context = local["contexts"][word][i]
                proofs[word].setdefault(locator[2], (locator, context))
    if set(map(int, blocks)) != set(range(1425)):
        raise ValueError("Block inventory does not match the final corpus")
    rows = []
    for word, scope in SCOPE.items():
        addresses = {context: locator for locator, context in proofs[word].values()}
        witnesses = sorted(addresses.values())
        minimum = max(0, len(witnesses) - REMOVED)
        lower = minimum * 1_000_000 / TOTAL
        rows.append({"lemma": word, "scope": scope, "addresses": witnesses, "minimum": minimum,
                     "lower_ipm": lower, "passes": lower >= 0.5})
    receipt = {"corpus": "FMC", "corpus_tokens": TOTAL, "removed_document_bound": REMOVED,
               "block_hashes": blocks, "address_columns": ["block", "record", "document", "offset"],
               "rows": rows}
    Path("fmc-r11-receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    build()
