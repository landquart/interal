# D406 — owner exclusion superseding one D405 review decision

**Beißreflex #408413:1**, the fishing meaning, is excluded from active use as a FLEX candidate in the development review view. The new status is `owner_excluded_reviewed_scope`; the active reviewed model is null. It supersedes the D405 reviewed binding without deleting the D405 evidence, asserting an etymological disconnection, or altering any prior decision. The original source gloss, the later reviewed gloss (kept as history), and the underlying word and model are unchanged.

Only this German sense is affected. The other meanings of Beißreflex, all meanings of *sally*, raw scope statuses, confirmed memberships, exclusions predating D406, identifiers, frequency and rank data, the tracked unified index, and production are unchanged. This is one owner exclusion, not a new model assignment.

The reviewed unresolved count remains **21** (17 EN, 4 DE); four reviewed dispositions now comprise **3 active bindings and 1 owner exclusion**. The unchanged raw unresolved count is **25** (18 EN, 7 DE).

Apply to the verified D405 build using `python replay.py BASE --dry-run` and `python replay.py BASE OUTPUT`. Base must include the exact prior D405 binding digest. The replay compares all existing schema objects and table data including duplicate multiplicity; CI reconstructs the chain from the pinned original database.
