# D404 — reviewed national interpretations

This package applies the three documented interpretations from [the approved editorial note](https://github.com/landquart/interal/commit/39c8460bfb093baa3a2b819f121b6785cf9671c7) at the exact source IDs and slots:

| Exact reading | Existing model | Admission |
|---|---|---|
| EN effective #44349:5 | `stage643:development-model:fac:en:latin-pivot:effectivus` | None |
| DE kontextsensitiv #110454:3 | `stage643:model:tex:de:prefix:together:con` | None |
| DE Mirakelfrucht #578819:0 | `stage643:model:mir:de:latin-pivot:miraculum` | None |

It appends a binding table `stage643_v404_reviewed_scope_bindings` and a joined view `stage643_v404_reviewed_scope_formation` to a separate SQLite copy of the unified snapshot at `88686291c26c98617abb13f401394843a194f08f`. The view preserves `original_slot`, `exact_whole_slot_model`, and `exact_whole_slot_status` verbatim. It exposes separate `reviewed_gloss`, `reviewed_scope_model`, and `reviewed_scope_status`. Only resolved **editorial readings** carry a binding; no rank, frequency, canonical membership, exclusion, source record, or production artifact changes.

D403 raw unresolved remains **25 (18 EN/7 DE)**. D404's corrected analysis has **22 unresolved (17 EN/5 DE)**, plus 3 separately documented reviewed-scope formations pending ordinary admission. Do not equate development-only coverage with an admitted membership or global index completion. Do not sum these two counts. See [the remaining queue](remaining-22.md) for precise shared blockers.

```sh
zstd -dq interal-associative-index.sqlite.zst -o d403-unified.sqlite
python replay.py d403-unified.sqlite --dry-run
python replay.py d403-unified.sqlite d404-reviewed.sqlite
```

The original file is checked before and after by SHA-256. The builder checks full frozen census rows, source slots, anchor and manifest hashes, original schema and data (all 563 prior tables, both directions, including duplicate multiplicity), integrity and foreign keys. A separate local output was built twice from the same immutable input, with byte-identical physical and logical SHA-256. The workflow replays and checks the published commit against the local receipt (physical layout may differ by SQLite version). See [loci.json](loci.json) for exact evidence and [local-verified.json](local-verified.json) for the trace summary.
