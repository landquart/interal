# Stage 6.4 — additional candidate retrieval and archival model audit

Two optional, candidate-only source channels were implemented after the last acceptance checkpoint. Directed dictionary-link closure has no depth cap and retains source locators, spelling-level ambiguity and first witness paths. GLeMM expansion uses only exact endpoints on those paths and a fixed source stem; it does not infer a derivational direction or membership. The builder does not access reference rows. The development diagnostic was scored separately after the overlays were built; validation and the independent test were not used for optimization. The archive is a scope-limited replay of retained source route logs because the raw pinned dictionary and GLeMM archive bytes could not be materialized in this session. No new gold or confirmed member was added.

## Results
- 84,296 historical articles, 909,272 retained general dictionary records and 1,301,370 retained compound dictionary records scanned; 365,922 lexical-link edge observations, 31,557 query/node witnesses, 5,698 new candidate pairs.
- 3,947,066 retained GLeMM observations per pass (overlapping logs, not unique source rows), 9,424 stem/query associations, 8,556 additional pairs. 16 transactional checkpoints; an initial slow implementation timed out, so the final implementation uses per-log transactions and set-based SQL. Repeating the completed phases preserves the database bytes. Two fresh builds of each overlay produced identical SHA-256. No modification of the 5,484,693 existing candidate pairs, confirmed scopes or history.
- Development: 6,292 → 6,308 of 7,108 (88.52% → 88.75%), 800 remaining archived spelling misses. Chain contributes 15, GLeMM 1; high additional candidate cost for small measured gain. Both channels are optional experimental layers. No independent membership precision/recall/F1 claimed.
- Reopened all 4,362 archival model pools, 8,224 active archive slots. 7 empty pools, 2,182 singleton pools, 2,173 multi-slot pools with ambiguous frequency leaders; no strict multi-slot spelling F leader. Existing F intervals are used unchanged; there are no sense-IPM-certified slots. 10 old representatives no longer active; no final representative selected. Exported exact lookup for 91 already-confirmed working member scopes (88 owner-authorized and 3 prior). This does not infer new membership or validate the open models.
- Ten deterministic unit tests, full base/overlay integrity and FK checks, disjoint union audit. Exact base hash unchanged. No production switch.

## Reproduction
Extract source-code.zip. Use the exact base effective-index.sqlite from Interal_6.4_owner_batch_applied.zip; historical-articles.jsonl.gz from Interal_6.4_batch_review.zip; Interal_6.4_final_provenance_1.zip and _2.zip; frozen-evaluation-rows.jsonl.gz from Interal_6.4_effective_owner_index.zip. Paths/hashes are in the receipt. Python 3.11+ (optional orjson acceleration, stdlib fallback). Commands:

```
python chain_search.py BASE HIST PROV1 PROV2 CHAIN_DIR
python glemm_chain.py BASE CHAIN_DIR/chain-overlay.sqlite PROV1 PROV2 MORPH_DIR seed
python glemm_chain.py BASE CHAIN_DIR/chain-overlay.sqlite PROV1 PROV2 MORPH_DIR expand
python glemm_chain.py BASE CHAIN_DIR/chain-overlay.sqlite PROV1 PROV2 MORPH_DIR finish
python model_frequency_audit.py BASE MODEL_DIR
python verify_delta.py BASE CHAIN_DIR/chain-overlay.sqlite MORPH_DIR/glemm-overlay.sqlite FROZEN AUDIT_JSON
python -m unittest -v test_chain test_model_frequency
```

Large databases and source logs are retained in the local checkpoint archive, not copied to GitHub. Source bundle is pinned. CI checks the code and deterministic fixtures, then runs the full npm test; the full raw-data audit was performed locally. The previous post-batch 567-record audit reported by the owner was not recovered, so the earlier snapshot is not treated as a replacement. Scientific acceptance, independent adjudication, quantitative gate approval, complete model/representative validation, and production build readiness are still unproved. Stage 6.4 remains incomplete under §17.
