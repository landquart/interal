# V181 source-native IPM corrections — 2026-12-10

Development-only, evidence-bearing delta on the immutable V181 base. Reconstruct the base with the three parts and SHA256SUMS in `../exact-backup/`. The delta corrects 2,705 source intervals/points for 2,669 canonical lexemes. All 23 approved lists remain pinned. Original data was scanned for 22 sources (52,071,253 rows); the Leipzig edition is still unidentified. No changes to family membership, source list contents, model ownership, or association strength.

The itWaC full lemma export contains 4,724,603 rows, mass 1,909,826,324; two source-locked official corpus-info records establish 1,909,826,323 tokens. Use the official denominator instead of the filtered adaptation mass 1,559,249,022. Correct existing proved lexical allocations only if the historical count reconciles uniquely with the raw count. Other positive raw rows supply bounds, not sense-level points. Source-native POS evidence is restricted to matched canonical heads. Prior evidence is retained. The corrected F is computed from the current source intervals, without clipping it against obsolete aggregate F constraints. Six otherwise unchanged profiles needed formula re-evaluation.

## Replay
From repository root, with Python 3.11+ and zstd installed:

```sh
BASE=associativvordes/audit/stage643-v181/exact-backup
D=associativvordes/audit/stage643-v181/ipm-correction-20261210
M=associativvordes/retrieval-optimization/models-6.4.3/ipm-reconstruction
cat "$BASE"/V181.sqlite.zst.part-{00,01,02} | zstd -d -o /tmp/V181.sqlite
python "$D/apply_correction.py" --base /tmp/V181.sqlite --patch "$D/corrections.jsonl.gz" --audit "$D/source-audit.json" --manifest "$M/source-manifest.json" --output /tmp/V181-ipm-corrected.sqlite --receipt /tmp/V181-ipm-receipt.json
```

`stage643_model_rank`, `stage643_working_rank`, and `stage643_current_recorded_pool` in the replay output are the corrected frequency-rank views. Historical rank receipts are unchanged. Italian external spelling caps (and unresolved prior caps in affected languages) are held for revalidation, not reused as new certificates. No global maximum or P selection is certified.

`build_correction.py` rebuilds the compact delta from the source-locked scans created by `ipm-reconstruction/prepare_inputs.py` and `scan_sources.py`, plus `scan_itwac.py` (import the existing `read_public_7z.py` using PYTHONPATH). Use the archived source artifacts identified by the existing source manifest and dictionary preparation script; do not substitute an edition. The source-audit receipt records the exact scan and input hashes. Raw intermediate scans and full SQLite copies are deliberately not committed.

Remaining work: 4,046 unbounded source intervals; unresolved finite homonym/sense allocations; independent source-normalization and external pool checks. Current source lexical points: 12,417; exact F profiles: 2,196. This is not a completion certificate for stage 6.4.3.
