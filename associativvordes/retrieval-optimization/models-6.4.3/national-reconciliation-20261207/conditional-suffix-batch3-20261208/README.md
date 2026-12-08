# Conditional V163: exact later suffixes, batch 3 (2026-12-08)

New exact English word-formation proofs: 9 (artificialness, evolver, heritably, immeasurableness, manipulatory, measurability, modernizer, provocable, validify). These proofs identify the documented first formative of an already derived source base and a later suffix in the exact dictionary reading. This update adds an evidence table only. It does not admit members, mutate earlier bindings or IPM, change a rank pool, or modify the normative index or main V181.

Conditional-only coverage: 397 initial → 378 before this batch → 369 after this batch (355 EN, 14 DE). Two independent builds were byte-identical. All 237 pre-existing SQLite tables and their schemas were unchanged in the audit. Integrity and foreign-key verification passed. The restored bytes matched the independent builds. There are 54 locally passing pre-existing targeted guard tests, and CIs must be checked separately. Do not equate this evidence batch with final model or representative certification.

## Exact replay

Using the national repository's existing page-delta replay script:

```sh
python3 replay_national_sqlite_page_delta.py restore INPUT.sqlite OUTPUT.sqlite batch3.delta.gz --expected-delta-sha256 d9164c2e3965f8d8714ff7e4a5892c82d4a0db03b74a4d0e3040ad70a7acda3b
```

- Required input SHA-256: `9677c985f29f089eab8f0c956a7afb5c0d5fbf9928aab20852ae6d8353d04108`
- Expected output SHA-256: `57d0a67353a72bf239ae7952e84a23efa783e8c382b0b0bacf5c7db1a816f66e`

To regenerate the reviewed plan, place the three pinned source files from `Interal_643_conditional_suffix_review_inputs.zip` beside `apply_batch3.py` and `decisions3.json`: `direct-suffix-leads.jsonl.gz`, `exact-parent-articles.jsonl.gz`, `conditional-base-anchors-v151.jsonl.gz`. Archive SHA-256: `7811bc6161c442d47c5a46bb9f496f7caadf9e3ec01d8627fa508f64457b6822`. For the residual anti-join, supply the original conditional-only queue from `Interal_V163_conditional_only_review.zip` and the three prior proof manifests from the audit directory. Input source corpus hashes and physical article row receipts are pinned in the applied audit and in `checked-articles.json`. All broad prefixes and protected readings remain outside this later-suffix step.

## Archived comparison recovered after the rank-free batch

The 10th proof in this run is `accompanier`, explicitly formed as `accompany + -er`. Its exact comparator existed in both archived rank mirrors of the retired broad `con` model but was absent from the live `companio` model. Recovered the same comparator into both active rank mirrors; its bounds, archived source data, and all memberships remained unchanged. No strict representative changed. Two builds and the separate byte replay matched; 238 pre-existing tables were audited with only the planned rank payload changes. The **final conditional-only remainder is 368** (354 EN, 14 DE), not a change to the main V181 queue.

On the rank-free output above, apply `archive.delta.gz` with expected delta SHA-256 `d547dd49339e07ed6d753d84fe12735145970d4e7b6fc3f868229d2fb82b39e1`. Recovered output SHA-256: `28002217d4a2bd0a106c43d67c85ef2cd7b55fc1654d7f073da5c5a6e5ecd7d1`. `apply_archived_accompanier.py` reproduces this step using the initial exact input and rank-free output above and the original `integrate163.py` from the pinned V163 replay package. Use the same residual anti-join with `--archived-audit archive-audit.json` for `final-queue-result.json`. Both versions are experimental.
