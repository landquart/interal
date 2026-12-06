# Stage 6.4.3: exact serial-formation graph (development checkpoint)

Inputs are locked by SHA-256 in the scripts and receipts. Stage 6.4.2 is frozen; no membership decisions, frequency observations, protected scopes or production data are modified. A later suffix inherits the earliest documented component only from a proven exact parent within the same family and language. This is a conservative evidence reuse experiment, not a new linguistic acceptance criterion. No inference from spelling alone. The six native edition caches contain only captured articles, not complete dictionaries.

## Result

- 248 exact Spanish intake bindings, followed by 26 archive/serial graph bindings (15 es, 7 fr, 4 it). 5,883 → 6,157 active documented bindings. 3,029 registered models, 3,028 active. 517 working and 1,149 conditional representatives; 243 strict winners within the finite admitted pool, 106 within the captured frontier. Zero global certificates. 2,119 admitted scopes remain without model proof, plus 39 owner-pending scopes; these queues must not be interpreted as rejected memberships. Ten former working representatives were withdrawn after discovering competitors. 56,650 per-source IPM observations unchanged. All outputs reproduced byte-identically on a separate replay. SQLite integrity_check ok, foreign_key_check empty. 240 existing regression tests + 17 frequency tests + 8 graph tests passed locally.
- 142 unresolved graph targets retain their dependency evidence. 16 archival identity mismatches held, not promoted. Strict Latin graph experiment: 40,159 head keys, 9,224 simple edges, 154 exact family-language anchor keys (217 seed scopes), zero new proven model bindings. Frozen Lewis–Short source SHA-256 933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32, artifact 15962957631 (run 47591637945). This negative result does not rule out other historically supported routes.

## Replay

Python 3.12-compatible, standard library plus the existing checked-out model and automatic-frequency scripts. The original source archives and locked owner/frequency databases are external inputs, not silently replaced. The source-lock snapshot for the existing tools is 7c5328626f8b04498b117f6a3fa0627bda3fa9d9; original intake decisions source commit edfb2c55858d208c6d3c9fb97accc63f030b8d6d. Native edition artifacts from run 47424285269: de 15888987561, en 15888429424, es 15887999011, fr 15890127675, it 15889828879, ru 15889247612. Archive source rows artifact 15334035661. The packed article cache is a derivative extraction; use inspect_routes.py to regenerate/verify against the exact original bytes. That diagnostic script and probe_latin_graph.py record the local paths used in the experiment.

```
python propagate_confirmed_suffix_models.py --index INPUT_IPM_SQLITE --base OWNER_SQLITE --source FIXED642_DIR --frequency FREQUENCY_SQLITE --work MODELS_DIR --auto AUTOMATIC_FREQ_DIR --out result
python build_graph.py --index result/index.sqlite --queue result/remaining-model-scopes.jsonl.gz --cache article-cache.jsonl.gz --archive ARCHIVE_SOURCE_ZIP --base OWNER_SQLITE --source FIXED642_DIR --work MODELS_DIR --out graph
python apply_graph_delta.py --index result/index.sqlite --base OWNER_SQLITE --frequency FREQUENCY_SQLITE --work MODELS_DIR --delta graph/graph-delta.jsonl.gz --queue result/remaining-model-scopes.jsonl.gz --out result2
PYTHONPATH=MODELS_DIR python -m unittest test_exact_serial_graph
```

All output directories must be new. For rollback, retain the input SQLite unchanged; use a new output directory. No global selection certification or production promotion. The full remaining queue and model-rank records are in the downloadable checkpoint. Full npm test is not required for these standalone experimental scripts; the shared engine was not modified. Local tests do not constitute CI of the published SHA.
