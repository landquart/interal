# Stage 6.4 — incremental development checkpoint

Previous checkpoint: 71f60d32c0dfbe1cd47673996dd0f61d949d6b4f. No full-index rebuild, no production changes. The revised two-criterion membership policy is unchanged.

## Measured results

Original development v2: 931/7108 (13.10%); previous optimized union: 4915/7108 (69.15%). Existing Russian projection adds 32 hits, then untyped etymology-link retrieval adds 94. Current exact spelling retrieval union: 5041/7108 (70.92%); 2067 still missing. These are candidate diagnostics, not membership recall. Original v2 row-level overlap remains unavailable, so no exact union with the old v2 is asserted.

New SQLite overlay: 1,730,829 query/language/spelling pairs, up from 1,534,294. Original masks and prior scoped decisions preserved exactly; SQLite integrity and foreign-key checks passed, and all 7,108 development rows match the measured union. The overlay SHA256 is 1b1123802de980b407bc0353d34710596eea50a70b61104f935873eac5f4613a. The old reference is unchanged.

## Source evidence and model review

All 2,193 previous missing development records were reopened diagnostically. 263 have exact reading and etymology text; 769 have text but the reading is unresolved; 1,161 have neither text nor link in the checked dictionary articles. These counts concern the previous missing cohort, not just current misses. The plural etymology_texts field was restored; unknown-language link routes remain proposal-only. The first untyped experiment failed on duplicate decision export key; fixed in 3f2eccfbfe9a36583de16c3da2bd2e01850dfff6 and rerun successfully.

24 unresolved development records were reviewed by the assistant using the exact pinned text and cited external Latin morphology sources. Eight eligible proposals and sixteen unresolved cases; no new canonical memberships, no user approval implied, no independent gold or precision estimate. All 2,193 evidence worklist records remain retained. Do not extrapolate these 24 decisions to other meanings or languages. The remaining 2,169 were not individually adjudicated.

## Verified CI and resumption

- 46779365888 success, artifact 15554414976, SHA256 d61d97629ef97aed5dc2bdd6a96671357bd150078a7b51d8319e4bd92c413d1c.
- 46780299746 success, artifact 15556632494, SHA256 91d2b313d720bdb3fc8c1abaa969881094576e459a55d2507c3d5907a2674fa1.
- Local incremental merge: verified exact preserved masks and decisions; shared engine unchanged, full npm test not rerun.

The original GLeMM archive and old v2/catalogue SQLite archives remain unavailable from the project library (raw-byte materialization denied); exact GLeMM raw and Git recovery previously failed. No source was substituted. The final independent control evaluation, model/representative certification, and final index build are not performed. Reattach GLeMM-2.0-39502017(2).zip, Interal_6.4_policy_retrieval.zip, Interal_6.4_catalog.zip, reconcile originals against pinned hashes, complete the targeted morphology and unresolved cases, then freeze before control evaluation. Stage 6.4 remains incomplete.
