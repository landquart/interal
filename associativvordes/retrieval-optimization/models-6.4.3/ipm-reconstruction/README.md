# Source-locked IPM reconstruction (development only)

Inputs: exact V181 SQLite (SHA-256 pinned in `prepare_inputs.py` and `integrate_corrected_ipm.py`), original source and dictionary artifacts identified in `source-manifest.json` and `prepare_inputs.py`. Place the downloaded GitHub Actions ZIPs in `$ARTIFACTS`, preserving `github-actions-artifact-<id>.zip`. Python 3.11+ and libarchive are required. No historical SQLite or raw corpus dumps are stored here.

```
python prepare_inputs.py --base "$V181" --artifacts "$ARTIFACTS" --out .
python scan_sources.py --root "$ARTIFACTS" --manifest source-manifest.json --targets targets.json --out native
python -m unittest -v test_reconstruction
python integrate_corrected_ipm.py --base "$V181" --folder . --out "$REBUILT"
```

The native-source report lock is checked before integration. Prior proofs remain in the database; source-annotated lexical head estimates are not certified sense frequencies. Count-only exports without matching context or verified denominators remain unresolved. The old representative certificates are invalidated, not replaced by guessed selections. Production is unchanged. This is a partial frequency recovery, not certification of every IPM.
