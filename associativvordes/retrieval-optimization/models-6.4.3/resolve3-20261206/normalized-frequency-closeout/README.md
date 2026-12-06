# Stage 6.4.3: normalized frequency closeout (research projection)

The 58 historical formation records were not reopened. No changes to owner decisions, memberships, model bindings, weights, formulas or production. The stage is **not certified complete**; the automatic processing pass is complete. Unknown upper bounds and tied/overlapping intervals remain explicit.

## Replay (Python 3.11+)

Use the preceding `Interal_643_IPM_head_resolution_20261206.zip` SQLite (SHA-256 `5e5988aff318081a713d66cc93074a02e1fe3807e18d33bd6e078711e6d1d1ae`), original 23 approved lists at their exact locked paths, the included POS proofs, and the six included dictionary scan artifacts. Put all scripts in one directory (or make `full_scan.py` and `resolve_head_ipm.py` available on PYTHONPATH).

```sh
python -m unittest -v test_closeout
python normalize_ipm_bounds.py --index /path/to/previous/index.sqlite --source-root /path/to/approved-list-root --out normalized
python pos_caps.py --index normalized/index.sqlite --index-sha256 297bd6646e1ddc2803467d107b935b72f53f857964fb7da8e996217b76eebe32 --proof-root evidence/pos --out pos
python complete_heads.py --index pos/index.sqlite --dictionary-artifacts evidence/dictionary --out final
python audit_closeout.py --index /path/to/previous/index.sqlite --out normalized --report audit-normalized.json
python audit_closeout.py --index normalized/index.sqlite --out pos --report audit-pos.json
python audit_closeout.py --index pos/index.sqlite --out final --report audit-head.json
```

The normalized-list upper uses the calculator's trim/lower/NFC behavior, with conservative broad spelling sums where an exact normalized key exists. Absent keys remain unknown. POS caps come only from locked CORPES and Sharoff archived proof rows that match exact current scope and literal approved-list aggregate; conflicting prior values were not overridden. Complete dictionary scans are pinned to the same previous source versions; unique head points require explicit matched archived dictionary locators, no competing form/alias and agreement of English and native inventories. Shared archive IDs receive the same head-level property only when every ID passes that gate; do not sum it over IDs or assign the head aggregate to a specific sense.

See `closeout-receipt.json`, all three stage receipts, independent audits, replay hash comparison, and `remaining-exact-evidence.jsonl.gz` for exact unresolved model candidates and source intervals. The full database is delivered separately from the repository receipts. Original frequency sources are not duplicated in the archive; their hashes and locations are in the first receipt and SQLite. No unseen source cutoff is assumed. The six dictionary scan artifacts contain only target records with source line numbers and raw hashes, not complete dictionary dumps.
