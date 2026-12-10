"""Versioned current frequency profile contract.

D333 repaired historical snapshots. All subsequent patches to a snapshot
carrying this contract must recompute metadata from the entire source roster,
rather than retain a legacy point/coverage flag or weighted IPM.
Older immutable checkpoint replays retain the old format for reproducibility.
"""
from collections import defaultdict
from fractions import Fraction
import math

WEIGHTS = {"subtitles":Fraction(3,10),"normative":Fraction(3,10),
           "web":Fraction(3,10),"mixed":Fraction(1,10)}
CONTRACT_TABLE = "stage643_ipm_profile_metadata_correction_d333"

def has_contract(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                      (CONTRACT_TABLE,)).fetchone() is not None

def outward(x, upper):
    if x is None:
        return None
    if not x:
        return 0.
    f = float(x)
    b = Fraction(f)
    if upper and b < x:
        return math.nextafter(f, math.inf)
    if not upper and b > x:
        return math.nextafter(f, -math.inf)
    return f

def profile_metadata(cfg, values):
    if not cfg or set(cfg) != set(values):
        raise ValueError("source roster mismatch")
    by = defaultdict(list)
    for source, (lo, hi) in sorted(values.items()):
        if not (math.isfinite(lo) and lo >= 0 and
                (hi is None or math.isfinite(hi) and hi >= lo)):
            raise ValueError("invalid source interval")
        by[cfg[source]["category"]].append((lo, hi))
    weight = sum(WEIGHTS[k] for k in by)
    lower = upper = Fraction(0)
    for k, ivs in by.items():
        w = WEIGHTS[k] / weight
        lower += w * sum(Fraction(x[0]) for x in ivs) / len(ivs)
        upper = (None if upper is None or any(x[1] is None for x in ivs)
                 else upper + w * sum(Fraction(x[1]) for x in ivs) / len(ivs))
    complete = all(v[1] is not None for v in values.values())
    return dict(typed_frequency=complete, source_bounds_complete=complete,
                weighted_IPM=[outward(lower, False), outward(upper, True)],
                source_counts={k: len(v) for k,v in sorted(by.items())})

def apply_metadata(profile, categories, meta):
    """Update only fields defined by the frequency contract."""
    profile.update(typed_frequency=meta["typed_frequency"],
                   source_bounds_complete=meta["source_bounds_complete"],
                   weighted_IPM=meta["weighted_IPM"])
    for k, v in categories.items():
        v["source_count"] = meta["source_counts"][k]
    profile["categories"] = categories
    return profile
