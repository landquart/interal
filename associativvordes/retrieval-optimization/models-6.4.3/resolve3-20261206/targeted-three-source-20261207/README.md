# Stage 6.4.3: targeted three-source evidence replay (2026-12-07)

Input SQLite: `Interal_643_targeted_evidence_frontier_20261207.zip`, SHA-256 `7cc7dccf1bf7a20e9cf31308b8d40152024a4ce585d9be2a6f7b0ac6cc2c8464`; external ledger SHA-256 `3ad7fe583787ef64b1f74d292a15efd47b1edf3f03205e83b40c137302d011d9`. The earlier less conditional source-envelope projection remains unchanged. This package inherits all previous conditional assumptions and adds three explicitly conditional evidence lanes. It is not production or a globally certified index.

## Result

The Russian subtitle corpus's original 1,423,050 rows and 152,944,432 retained token denominator reproduce the historical census. A pinned pymorphy3 2.0.6/OpenCorpora 2.4.417150.4580142 targeted paradigm scan looks up 814 forms for 41 eligible heads, 38 locally reconcile the full approved mass by historical per-form rounding, 37 new lower bounds. No claim that the morphological dictionary has every possible reading or that the isolated forms have contextual POS labels.

BNC: pinned original wordforms, original count column and pinned English lookup; 405 local head buckets reconcile the approved mass under aggregate or per-form rounding. Of these 197 yield new conservative dictionary-supported lexical lower bounds. This is conditional local reconciliation; the full historical spaCy transformation has not been recovered, and numerical equality alone is not proof of global preimage identity.

Spanish: SLR21 exact raw archive recovered from a publisher-listed mirror, SHA-256 `505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d`, 2,976,458 wordforms and 1,030,901,626 counts. The historical normalization denominator and pre-wordform cutoff are from the prior verified source replay. For 59 exact archived lexical heads with concordant explicit modern noun/adjective/adverb paradigms in two pinned dictionary editions, compute a conservative raw+approved spelling mass envelope including a positive per-form cutoff allowance. These are conditional finite form-inventory bounds; incomplete paradigms, verbs, unresolved heads, and uncertain identities remain held. Do not equate absence in a truncated list to zero. The full Stanza contributor mapping is not re-created here.

292 source-pair bounds applied (one proposal conflicts with earlier F constraints and is held), no lexical point or observed spelling IPM altered, no membership or formation decisions changed. Main conditional projection: 2,628 unique documented representatives, 1,842 unique against recorded competitors, 768 unique documented with recorded competitor blockers, 18 coverage rechecks, 1,086 overlapping documented competitions (411 with unknown upper and 675 finite), one empty model. Working rank adds one unique model. No global certification or stage completion claimed. All 56,650 pairs, 14,440 lexemes, 5,897 external spellings and 7,431 dispositions audited independently. Eleven tests pass, two integration runs produce seven identical output SHA-256 values. Previous planning/disposition tables remain historical; the active rank tables and `stage643_targeted_original_disposition` reflect this replay.

## Replay

Python 3, pinned pymorphy3 packages as above. Required raw inputs are source-locked by the scripts; raw corpora and dictionary editions are not redistributed. The previously retrieved dictionary artifacts are from runs 47696232811 (all six editions; older `complete-artifacts`) and 47709893797 (five editions; `dictionaries`), and the SLR21 source artifact is 16014867384 from run 47714518711. Russian original and lookup tables from run 47705623440, BNC raw from artifact 16009954463. Use the original `targets.json.gz.b64.txt` from `Interal_643_surface_frequency_20261207.zip`.

```
python -m unittest -v test_target
python ru_target.py --index INPUT --raw 2018-ru.txt --approved APPROVED_RU --dictionary-artifacts COMPLETE_ARTIFACTS --out proof-replay
python bnc_target.py --index INPUT --raw bnc-clean2.num --approved APPROVED_BNC --lookup en.lookup.gz --dictionary-artifacts SURFACE_ARTIFACTS --targets TARGETS --out bnc-proof-replay
python slr_target.py --index INPUT --artifact SLR21_ARTIFACT --approved APPROVED_ES --dictionary-artifacts SURFACE_ARTIFACTS --targets TARGETS --older COMPLETE_ARTIFACTS --out slr-proof-replay
python integrate.py --index INPUT --external EXTERNAL --proofs proof bnc-proof slr-proof --out result-replay
python audit.py INPUT EXTERNAL result-replay
```

The companion archive contains the full updated SQLite, current rank ledger, source-bound packets, replay and audit scripts, and unchanged external ledger. Original source documents/rows remain in their locked prior artifacts. Further rank closure needs actual source-specific evidence, not imputed F midpoints, forced zero, or a lexical-form heuristic tie-break. In particular, even in the current conditional projection the German `ag/agens` model has Agent [11.927890951,56.147688763] and Agentur [50.322912551,50.322912551]; neither dominates at the stored interval bounds. The single empty model `serv/fr/-iette` has no confirmed membership for a representative. Do not create one to fill a table.
