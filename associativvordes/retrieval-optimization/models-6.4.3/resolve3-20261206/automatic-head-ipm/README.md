# Interal 6.4.3 — automatic lexical-head IPM resolution

Research projection, not acceptance or production. This increment uses the full verified IPM scan (input index SHA-256 `ad5281ef6263540b81ba6278b1f980cae44ae2f9c6d30726d3207fc7ebab5f6a`). It does not repeat the scan of the approved lists, reopen formation decisions, change memberships or model identity, or change F weights/formula. No protected decisions were modified.

## Reproduction

Python 3.11+ (stdlib only). Extract the previous `Interal_643_IPM_full_verified_20261206.zip` and locate its `index.sqlite` with the exact input SHA. Extract `Interal_643_locked_dictionary_evidence_20261206.zip` to a directory. It contains original targeted dictionary scan artifacts, not synthetic fixtures.

```sh
python -m unittest -v test_resolve_head_ipm
python resolve_head_ipm.py --index /path/to/previous/index.sqlite --dictionary-artifacts /path/to/dictionary-artifacts --out /path/to/result
python audit_head_ipm.py --index /path/to/previous/index.sqlite --out /path/to/result --report audit.json
```

The input is read-only. Output is atomic; a pre-existing result is never overwritten. The full scan dependency is included. Each dictionary artifact is tied to the previous exact original-source pin, complete edition scan receipt, target pin, artifact SHA, line count, record-output SHA and original line SHA. The six target subsets are not full dictionaries. The single-head gate requires exact native and English target records (English alone for English), a single index lexeme ID, matching POS, no recorded competing etymological/form/alias senses or attested inflection of another head, existing binding with a source-record hash, and no conflicting retained source frequency. Only a literal unique exact raw frequency row without normalization variants can yield a new point. This gate extends prior single-head review to the six languages in a separate experimental projection. Dictionary-supported head allocation is not independent corpus token POS tagging, does not certify individual sense IPM, and cannot prove unseen homonyms absent. No automatic promotion to production or global competitor coverage.

## Result

- 56,650 source-specific IPM records for 14,440 lexemes, 4,438 additional dictionary-supported lexical-head points on 1,517 lexemes. Prior conflicting evidence (14 lexemes) is kept unchanged.
- Canonical pool: 2,220 unique representatives, 1,494 overlaps, 1 model without confirmed candidate. Working pool: 2,221 / 1,494 / 1. 179 additional unique representatives in each projection; 481 eliminated candidate occurrences in each; no previous unique winner changes.
- 13,031 unknown IPM upper bounds remain. Of the 1,494 unresolved canonical competitions, 1,010 include an unknown IPM upper bound and 484 have finite overlapping F intervals. A missing confirmed candidate is separate. No frequency or cutoff is invented; no arbitrary tie break. Global certification remains 0; stage completion is false. Coverage certification requires evidence of the full relevant candidate horizon, not just winning the recorded pool.
- 14 new unit tests passed; independent audit checked every source pair, new point, formula on updated lexemes, membership/binding identity, ranking and output hash. A repeat run produced identical output hashes and receipts.

`result/remaining-models.jsonl.gz` contains every unresolved model, its surviving candidates and intervals. `result/new-IPM-evidence.jsonl.gz` provides row-level provenance. All original IPM and formation evidence remains in the SQLite index. `result/receipt.json` records exact input/output hashes and source IDs; `audit.json` records independent totals.
