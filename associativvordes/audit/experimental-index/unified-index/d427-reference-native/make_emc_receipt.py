"""Generate the public receipt. Private contextual excerpts stay in the local scan output."""
import collections
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCOPE = {
    "abolish": "02427334-v", "punish": "02499629-v", "define": "00957378-v",
    "invest": "02271137-v", "invite": "01063695-v",
}
FOCUSED_DEFINE = [0,1,2,3,5,10,12,16,19,21,23,25,27,29,30,31,32,33,36,37,38,
                  43,44,47,49,50,51,52,54,56,57,62,63,65,70]


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


def run():
    manifest = (HERE / "emc-stage2-manifest.json").read_bytes()
    reference = "e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4"
    if digest(manifest) != reference:
        raise ValueError("Wrong EMC clean manifest")
    losses = json.loads(manifest)["primary_not_reselected_documents_by_genre"]
    regular = read("emc-r10-private.json")
    focused = read("emc-r10-def-private.json")
    decisions = read("emc-decisions.json")
    total = 50335501
    rows = []
    for lemma, scope in SCOPE.items():
        nominated = [regular[lemma][index][1] for index in decisions[lemma]]
        if lemma == "define":
            nominated.extend(focused[lemma][index][1] for index in FOCUSED_DEFINE)
        addresses = sorted({locator[1]: locator for locator in nominated}.values())
        counts = collections.Counter(locator[0] for locator in addresses)
        floor = sum(max(0, count - losses.get(genre, 0)) for genre, count in counts.items())
        rows.append({"lemma": lemma, "pos": "v", "scope": scope, "addresses": addresses,
                     "witnesses_by_genre": counts, "proven_minimum_tokens": floor,
                     "lower_ipm": floor * 1_000_000 / total, "threshold_ipm": 0.5,
                     "passes_threshold": floor * 1_000_000 >= total * 0.5})
    receipt = {"corpus": "EMC", "corpus_tokens": total,
               "stage1_archive_sha256": "c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a",
               "stage2_manifest_sha256": reference, "max_removed_documents_by_genre": losses,
               "address_columns": ["genre", "document_id", "unicode_codepoint_offset"],
               "method": "Count one manually confirmed token per unchanged Stage1 document. Subtract the maximum loss of Stage1 documents per genre. Count no other tokens.",
               "rows": rows}
    (HERE / "emc-r10-receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    run()
