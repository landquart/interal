"""Bind three owner dispositions to the documentary archive, not to the gold index."""
import json
from exact_archive import scope
from retrieval import check_pin

PIN = "4442f0945d4e8677221b4d394b9f7d6c5a6b2daa45028fbad19a32a88fc65466"
EXPECTED = {
    ("vest", "fr", "transvestite", "12948"): ("reject", "owner_rejected"),
    ("pan", "es", "panificador", "13037"): (
        "accept_only_if_dictionary_attests_exact_reading", "not_accepted_condition_not_verified"),
    ("carn", "ru", "карнивор", "13161"): (
        "accept", "owner_accepted_not_independently_verified"),
}


def load_owner_exact_readings(path, documentary_review):
    check_pin(path, PIN)
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["entries"]
    if (
        data["schema"] != "interal/6.4.1/owner-exact-reading-decisions/1"
        or any(data[k] is not False for k in (
            "documentary_review_changed", "independent_gold",
            "canonical_membership_changed", "production_changed"))
        or len(rows) != len(EXPECTED)
    ):
        raise ValueError("Invalid owner exact-reading ledger")
    result = {}
    open_keys = {k for k, r in documentary_review.items() if r["classification"] == "exact_reading_open"}
    for r in rows:
        k = scope(r)
        recorded = documentary_review.get(k)
        if k not in open_keys or r["id"] != recorded["id"] or k in result:
            raise ValueError("Owner decision does not bind to one previously open reading")
        family = k[1].removeprefix("et11:family:")
        row_number = r["id"].removeprefix("et11:membership:")
        expected = EXPECTED.get((family, k[2], k[3], row_number))
        if expected != (r["owner_decision"], r["outcome"]):
            raise ValueError("Unexpected owner exact-reading disposition")
        if r["owner_decision"].startswith("accept_only_if") and not r.get("dictionary_sources"):
            raise ValueError("Conditional decision without dictionary check")
        result[k] = r
    if set(result) != open_keys:
        raise ValueError("Owner disposition is missing for a previously open reading")
    return result
