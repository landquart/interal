# Stage 6.4.1 supplemental replay

Development-only. Baseline 6308/7108; earlier checkpoint 6506/7108; primary supplemental 6551/7108, extended candidate review 6564/7108. These are spelling retrieval metrics, not scientific membership recall. No authority, frequency, formula, model, gold or production changes.

Complete pinned GLeMM 2.0 archive (SHA256 in full_replay.py and receipt), CC BY 4.0, author/source/revision and each input hash in run1/receipt.json. Wiktextract evidence derives from previously retained source archives, CC BY-SA; source article locators and exact raw record hashes preserved. Full original Wiktextract editions were unavailable in this continuation: raw materialization denied; no substitution. Previous full edition results remain pinned in parent checkpoint. Prior archive paths, source locks and original decisions are not overwritten.

Reproduce from retained input archives and scripts of parent checkpoint, using Python 3.12:

```
python full_replay.py RETAINED_LING64 INPUTS REDO567 GLEMM_ZIP run1
python historical_replay.py RETAINED_LING64 INPUTS REDO567 run1 hist1
python full_replay.py RETAINED_LING64 INPUTS REDO567 GLEMM_ZIP run2
python historical_replay.py RETAINED_LING64 INPUTS REDO567 run2 hist2
python consolidate.py . REDO567 INPUTS
python -m unittest -v test_closure
```

All 14 JSONL outputs from the two replay runs were byte-identical. Alternative experiment results included; primary candidate layer uses explicit historical paths and definition-supported GLeMM pairs. Wider candidate layer includes source-listed derivatives/descendants and labelled modern origin; neither tier proves canonical identity or membership. GLeMM broad pairs remain a separate exploratory queue. The selected witness for a pair is not an exhaustive enumeration of equivalent paths. Exact source data and alternative variant records remain available. No independent negative labels inferred from missing gold rows. Known scoped exclusion control: 13 original exclusions, zero newly promoted or newly hit by supplemental variants. Precision, scientific recall and maximum achievable retrieval coverage are unestablished. Provisional 45: 32 documented candidates, 3 form/alias, 8 historical phonological correspondence candidates requiring boundary decision, 2 exact identity/reading unresolved. 544 remaining incl. 487 Stage02 archive confirmations, 43 provisional, 13 exclusions, 1 frequency-only hold. The 487 confirmations are not missing canonical historical evidence; they lack the newly measured spelling route. Scientific closure requires full raw-source replay and independent membership validation. Candidate-only optional lookup; rollback by disabling overlay or reverting this commit.

## Modern graph saturation and source-root guard

`modern_saturation.py` scans the complete pinned GLeMM archive plus 3,230 retained modern dictionary articles. Unguarded connected components expose 19,028,284 reachable spelling pairs and five known excluded spellings. Do not select this mode. Directed definition paths expose 41,177 novel pairs and 16 original-gap hits; at least two of these are invalid paths from Latin homo (human) to Italian omologia and omozigote (Greek homos, same). `scope_guard.py` checks historical seed alignment, bound component roles, and optionally POS continuity. It audits 552 development seed nodes (134 exact head or documented full forms; 418 without demonstrated binding in this audit, not necessarily incorrect). Its typed-free-component mode generates ten candidate-only pairs and one novel original-gap spelling hit. The more expansive POS + definition mode generates 36,059 new candidates and 11 gap hits, not selected. Root anchoring alone does not establish continuity of senses or a canonical family correspondence. Existing graph paths and prior authority are unchanged, and the 6,552/7,108 primary and 6,565/7,108 extended totals are cumulative spelling retrieval, not revalidated membership or precision. 556 primary gaps / 543 extended gaps remain. The extended gaps include 486 archived confirmations, 43 provisional records, 13 scoped exclusions and one frequency-only hold. All 20 replayed files (14 historical/supplemental and 6 guard) match byte for byte. Guard output includes a complete 800-row audit and 552 seed records. Full modern and guard output archives are preserved separately; the compact Git archive deliberately omits bulk experimental edges/queues, whose SHA256 are in their receipts.

```
python modern_saturation.py RETAINED_LING64 INPUTS REDO567 . GLEMM_ZIP modern1
python scope_guard.py RETAINED_LING64 INPUTS REDO567 . guard1
python scope_guard.py RETAINED_LING64 INPUTS REDO567 . guard2
python -m unittest -v test_closure test_guard
```

The new lookup overlays are opt-in, candidate-only. A missing exact raw dictionary edition and incomplete independent lexical validation prevent declaring full scientific completion. No evidence is fabricated, no scoped exclusion is overwritten, no unbound seed is silently deleted, and the independent test split is not used for tuning. An empirical saturation of a retained source graph is not proof of completeness across unavailable sources.
