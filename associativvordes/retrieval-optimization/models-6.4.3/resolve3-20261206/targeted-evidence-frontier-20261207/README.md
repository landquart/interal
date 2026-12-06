# Stage 6.4.3: targeted evidence frontier

Input: conditional surface-frequency projection at 7c50e9ad7ce17d98fad788f812d422b8991e80e3, SQLite SHA-256 b8b14f620cb7a88e498fc90a152bd9bd7a2ff662ad54a55b27d83eb53acb39c4, external ledger SHA-256 3ad7fe583787ef64b1f74d292a15efd47b1edf3f03205e83b40c137302d011d9. The less conditional predecessor ee5382a071fdae72d336ff2557611fe5196f3742 remains unchanged. The results here inherit all conditional assumptions of the input; no new observation or confirmed membership is asserted.

## Result

The exact monotone projection of the retained F constraints onto each per-source IPM coordinate was tested for all 14,440 lexemes / 56,650 pairs. It provided zero additional bounds at the outward precision used (1e-6 IPM, 1e-9 F tolerance). No source value, lexical point, F interval, representative, or prior decision changed. All 7,431 dispositions across both projections are preserved. Main conditional projection: 2,607/3,715 unique in documented candidates, 1,827/3,715 strict against recorded competitors, 762 open recorded competitions, 18 coverage rechecks, 1,107 overlapping documented intervals, and one empty model. No global certification or stage completion.

For each overlapping documented model, enumerate the optimistic source-pair evidence frontier: 674 require at least one pair, 358 two, 70 three, 5 four, under the independent interval envelope, with ideal endpoint observations. These are lower bounds on the amount of evidence needed in favorable cases, not guaranteed closure costs. They do not account for additional unrecorded competitors or joint corpus constraints. The 2,699 deduplicated single-pair queries include sufficient lower/upper thresholds for potential direct winners and documented/recorded competitor eliminations. Multi-source requirements are preserved in the per-model plans, not dropped. All hypothetical values remain planning data and are not written as observations. Exact ties remain unresolved. No source or category was changed.

Independent audit: 56,650 unchanged frequency pairs, 14,440 unchanged lexical records, 7,431 model dispositions, 5,626 optimistic plans, 5,940 threshold checks, 2,699 deduplicated queries. Ten unit tests pass; two full executions gave five identical output hashes.

## Additional source probe (held)

Original BNC word-form list (Sharoff, https://ssharoff.github.io/frqc/, raw SHA-256 5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e). Reconstructed integer denominator candidate 95,796,123, but 4,886 approved rows do not exactly reproduce under a single six-decimal rounding after aggregation; 307 deviate by more than 1e-6. The current pinned spaCy lookup produces 65,509 exact rows of 79,804, not a reconstruction of the historical transformation. A run of en_core_web_sm 3.8.0 with spaCy 3.8.11 on the original 109,083 word-form rows timed out before producing a complete artifact. No BNC proposal applied. LIFCACH publisher explicitly warns about context-free type-list POS/lemmatization (https://www.sadowsky.cl/lifcach-es.html); no contextual POS assignment inferred from those tags. Recovery of the SLR21 original via direct download failed; no replacement source used. German Leipzig original version remains unidentified. New context-tagged or otherwise independently verified source-specific evidence is necessary; do not promote hypothetical thresholds to measured IPM.

## Replay

Python 3; use the two locked inputs from Interal_643_surface_frequency_20261207.zip.

```
python -m unittest -v test_targeted
python targeted.py --index /path/to/conditional/index.sqlite --external /path/to/conditional/external-spelling-bounds.jsonl.gz --out result-replay
python audit_targeted.py /path/to/conditional/index.sqlite /path/to/conditional/external-spelling-bounds.jsonl.gz result-replay
```

The SQLite delivered here contains unchanged IPM and rank tables plus the new evidence-planning tables. Retain all earlier files and decisions; never substitute the planning projection for an accepted production index.
