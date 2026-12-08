# Conditional V163: second exact later-suffix batch (2026-12-08)

Seven additional English source readings were verified against complete physical dictionary records and exact previously bound parent readings. This batch keeps the first documented formative of the selected parent. The explicit suffix in each child occurs later. The seven readings are recorded separately from candidate admission, membership, IPM, model ranking, and production.

The conditional-only pool was 397 at the pinned V163 split, 385 after the preceding two overlays, and 378 after this overlay (364 EN, 14 DE). The main V181 queue is not modified. No different previous roles were overwritten. Several German compound leads already have documentary roles from older batches and were not claimed as new.

## Exact replay

Use the repository's `replay_national_sqlite_page_delta.py`:

```sh
python3 replay_national_sqlite_page_delta.py restore INPUT.sqlite OUTPUT.sqlite batch2.delta.gz --expected-delta-sha256 6ac77c192b12cd0902715f2dbcfd45287f39b08d6f2c1519854280faad40a9d0
```

- Exact input SHA-256: `6f2022634a80b83296bfa49d24d5d6a2ba74d48df7994c90084f4368007a390a`
- Exact output SHA-256: `9677c985f29f089eab8f0c956a7afb5c0d5fbf9928aab20852ae6d8353d04108`

Both independent applications and the restored bytes matched. All 236 original SQLite tables and their schemas were unchanged; the single additional evidence table was audited against the exact plan. SQLite integrity and foreign-key validation passed. The pre-existing V154, V158 and V163 guard suites passed locally (11, 31 and 12 tests). The full stage and global representative certification are not claimed.

To regenerate the source-scoped plan, use the three pinned evidence inputs from `Interal_643_conditional_suffix_review_inputs.zip` (archive SHA-256 `7811bc6161c442d47c5a46bb9f496f7caadf9e3ec01d8627fa508f64457b6822`): `direct-suffix-leads.jsonl.gz`, `exact-parent-articles.jsonl.gz`, and `conditional-base-anchors-v151.jsonl.gz`. Place them alongside the supplied script and the new `decisions.json`. The output is pinned by the exact SQLite input, source locations, exact parent IDs and recorded frequency/rank guards. For the residual anti-join, use the original conditional-only queue from `Interal_V163_conditional_only_review.zip` and the two prior audited manifests from the same directory as this batch.
