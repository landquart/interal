# Stage 6.4.1 continuation — retained-cache witness audit

Parent: 9d7986b9a13028288d216db42d0e5ac035a22f58. Scope: experimental only; no new membership, no production changes, no independent test tuning.

Revalidated six exact SHA-256 inputs (see retained_bridge.py). SQLite full integrity_check and foreign_key_check: all three databases OK, zero FK errors. Four proposal layers: 5,466,255 + 18,438 + 5,698 + 8,556 = 5,498,947 mutually disjoint pairs. Development total 7,651; registered projection 7,108 (6,308 hits, 800 distinct misses). 543 unregistered rows are outside this metric. Exact ID/family/lexeme/sense checked for every registered row. Fourteen later scoped exclusions, including one baseline spelling hit. Full audit took 11.682 s.

## Alternatives
Retained capture is development-derived, not an independent full-source search. Historical/same-language: 32 pairs beyond the four frozen layers, 63 terminal witnesses, 25 miss spellings. All 23 non-excluded hits overlap earlier native/edition/owner recovery; two are known scoped exclusions (1100, 11992). Cross-language one edge: zero pairs. All typed bridges: identical 32 pairs / 63 witnesses / 25 miss spellings. Reject expansion as a new candidate layer: no additional useful spellings, and the two excluded scopes must not be promoted. False-positive rate on the other candidates not measured.

The reachability visited set previously discarded alternative terminal articles in edition_paths.py. A candidate-only traversal now retains terminal evidence independently of visited titles. On the retained cache, 17/32 pairs have multiple witnesses. Exact POS and normalized gloss binding improved from 5 to 6: Italian eretto (et11:membership:10005), adjective, 'erect, upright', source https://kaikki.org/dictionary/Italian/meaning/e/er/eretto.jsonl line 2, sha256 55abd82f962286a817490186c1ed26b6aba3d690455cfc958dc515161b07ef32, sense slot 0, template slot 0, bor+ from ērectus. No inferred membership or change to accepted correspondence. Retains one reachability path per intermediate node, all reachable terminal edges; not an enumeration of all alternative intermediate paths. Total 1.353 s, peak RSS 139280 KiB.

## Reproduction
From diagnostic-6.4.1:
- python retained_bridge.py --inputs /path/to/locked-inputs --output /path/to/output
- python audit_snapshot.py --inputs /path/to/locked-inputs --output /path/to/snapshot-receipt.json
- python -m unittest -v test_diagnostic test_retained_bridge

Input extraction: base.sqlite = effective-index.sqlite from owner_batch_applied; chain.sqlite and glemm.sqlite from chain_model_checkpoint; frozen.jsonl.gz from final_retrieval; worklist.jsonl and target-records.jsonl.gz from batch_review. Validate against PINS before use. Atomic output replacement; no mutation of input DBs.

## Limits
Earlier archive-ledger covers 800/800 dispositions: 660 historical confirmations, 81 owner routes, 13 later exclusions, 45 provisional Stage 1.1, one frequency hold. 6432/7108 prior combined spelling/owner coverage; 7049/7108 archive access (7094 including provisional), not scientific recall. New experiment adds no novel spelling hit. The late separate 567-record audit not recovered; original raw full source archives unavailable in this run. Full-source replay of alternative-terminal mode and independent membership quality remain unverified. Do not mark the stage scientifically complete.
