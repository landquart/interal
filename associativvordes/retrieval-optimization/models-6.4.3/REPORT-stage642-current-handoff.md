# Stage 6.4.2 — reviewed development queue and handoff

- Initial development queue: 123 archive groups / 281 exact scopes; 34 previously admitted. All remaining 247 independently adjudicated using pinned captured dictionary responses and per-scope editorial decisions. 243 admitted and four explicit holds. 277/281 admitted, 120/123 groups free from membership obstacles, zero unreviewed development scopes.
- 85 held identity decisions represent 76 unique archive scopes. All bound via explicit `query_metadata.previous_labels`, preserving historical family IDs as well as current element IDs. 24 previously documentary-supported scopes admitted in the experimental overlay, 46 retain the excluded state with the prior documentary negative proposal (not a new owner ban), six hold unresolved non-deformation. No production or canonical promotion.
- 15 exact source readings bound to documentary lexical heads. Distinct reading references retained; no frequency aggregation, independent lexical membership or global canonical identity inferred. External documentary heads are not global IDs; lexicalized adjectives are not collapsed into verb or noun senses.
- Applied overlay: 688 membership rows (421 prior + 243 + 24), 779 working memberships including the unchanged prior effective view. The complete handoff contains 688 model/frequency-unassessed rows and 15 source-reading links. Source captures and all previous packets remain pinned.

## Replay

1. `python apply_stage642_memberships.py --base frozen-base.sqlite --out previous.sqlite`
2. `python apply_stage642_queue_delta.py --base previous.sqlite --out reviewed.sqlite`
3. `python apply_stage642_identity_recovery.py --base reviewed.sqlite --out final.sqlite`
4. `python export_stage642_handoff.py --db final.sqlite --out handoff`

All three SQLite applications use independent copies; source bytes unchanged, output integrity and FK checks passed. The handoff export checks exact scope uniqueness and evidence references. The stored database SHA identifies the observed local snapshot, not an assertion that SQLite pages from every platform are identical.

## Remaining limits

This completes the documented development archive queue, not full stage 6.4.2. The protected 850 archive groups / 1,615 scopes require a separate frozen independent evaluation. The original 1,322-record mass intake (899 provisionally fresh, 423 held) remains unreconstructed at row level; receipts are available, but `scoped-owner-decisions.jsonl.gz`, `native-open-readings-220.jsonl.gz`, and the corresponding frozen evidence input are not available in the recovered snapshot. The 120 held-unresolved decisions and other unresolved documentary/identity classes of the prior packet are retained. The 4 held queue scopes and 6 held recovered archive scopes remain explicit, with their documentary reasons. No global canonical ID migration or complete index assembly has been certified. Fresh source editions were used as supplemental witnesses; some publisher notes (including PDF text-only observation) could not be reproduced as captured page bytes and are recorded as editorial supplemental observations. Independent validation and production remain untouched.
