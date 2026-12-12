# D405 — one reviewed national meaning (development only)

This migration inserts a separate interpretation of German **Beißreflex #408413:1**: “reflexartiges Zuschnappen eines Fisches nach einem Köder”. The exact original gloss refers to swallowing and is not changed. The journal and practitioner usage attest striking at the bait, not an obligation to swallow. The word remains **Beiß- + Reflex**, and D404 raw slots 0 and 2, the existing Reflex anchor `et11:membership:4293`, and the verified current FLEX `reflexus` model independently match. This does not claim a new admission, representative, or canonical decision.

Original exact whole-slot unresolved = 25 (18 EN, 7 DE) both before and after. Separate reviewed queue = 22 (17 EN, 5 DE) before, 21 (17 EN, 4 DE) after. All D404 objects, memberships, exclusion decisions, provenance, source glosses, IDs, frequency/rank values, and production remain unchanged; no alteration to the single Git-tracked SQLite archive. No `sally` adjustment.

Use the D404 reproducible SQLite as input. Run `python replay.py BASE --dry-run` then `python replay.py BASE OUTPUT`; OUTPUT must be a new path. Full legacy comparisons include table row multiplicity and all prior SQLite schema objects. CI verifies the same logical digest and invariants, independent of SQLite physical layout.
