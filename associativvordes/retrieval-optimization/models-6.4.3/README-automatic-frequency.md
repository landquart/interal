# Stage 6.4.3 — automatic source-locked frequency replay

Scope: the current experimental 6.4.3 overlay, not a reconstruction of 6.4.2 and not a production index. All inputs are read-only. This pipeline does not create membership or formation decisions.

## Run

Python 3.11+ (stdlib only). Use the four existing dependency modules in `models-6.4.3`: `model_frequency_proof_gate.py`, `replay_raw_ipm_sources.py`, `inventory_model_frequency_scopes.py`, and `frequency_source_spelling_cache.py`. The `--work` directory must also contain the pinned raw replay receipt and cross-source frontier. No network access is required after the approved inputs have been downloaded. `--cache` is optional and stores verified spelling-source lookup indices; each source hash is checked even on a hit. For a single full run, direct scan is sufficient.

```sh
python automatic_frequency.py \
  --base /path/to/effective-index.sqlite \
  --base-sha dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1 \
  --overlay /path/to/native-parent-overlay.sqlite \
  --overlay-sha 97fcf304c52117f47c7748cf2538dcf328933a811826d1c079d5b90c309c0923 \
  --lock /path/to/frequency-stage-4.7/source-lock.json \
  --lock-sha d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79 \
  --source-root '/path/to/frequency lists' \
  --work /path/to/models-6.4.3 \
  --pending /path/to/admitted-unbound-model-scopes.jsonl.gz \
  --frontier-receipt /path/to/frontier/receipt.json \
  --frontier-receipt-sha 99822880e14a8ba994f7230f71e4005c0007d6598b6183934c6a1d649980a5ad \
  --extra recovered-ipm.jsonl.gz \
  --extra-sha 68010ee0499918394c336e453b5ef25771b7777b900211cf10466d1325d2bb8c \
  --out /path/to/new-frequency-output
```

The base and overlay are from previous owner integration and fixed-642 native-parent handoffs; the 23 source files are the exact GitHub repository lists exported by Actions run 47587198491, artifact 15960658650. The supplied source lock verifies all bytes and row counts. The recovery script reconstructs the extra packet from the pinned validated canonical replay capture and original snapshot ZIP (artifact 15952125712), checking all 320 previous lower F values against the source IPM floors. Its command: `python recover_legacy_frequency_sources.py --capture PATH --archive PATH --overlay PATH --lock PATH --out PATH`. The archive and capture hashes are pinned in that script. The old publisher-specific POS/evidence reviews are preserved, not re-adjudicated or inferred from corpus spelling alone.

`--extra` is a digest-locked already-reviewed lexical-evidence packet, not an automatic linguistic labeler. Its source IDs, hashes, lexical IDs and scope are verified. A changed source lock invalidates old aggregate constraints and changed source-specific evidence. Re-run using a new reviewed packet when source identity changes; no old proof is silently transferred to a new corpus. `--allow-missing` explicitly permits missing source files and retains unknown intervals; never renormalizes for an unavailable source. Inputs require validated frontier receipt, so after new formation evidence or membership version, supply the matching fresh upstream overlay and frontier receipt. The output path must not exist; completion is atomic.

## Output

`frequency.sqlite` contains `source`, `spelling`, `lexeme`, `scope`, `model`, `pending`. Exact spelling observations and variant rows are retained separately from lexical IPM intervals. A spelling total is only an upper bound, not a positive lexical floor. Absent unknown-coverage lists give unknown upper bounds, truncated lists use a proven cutoff if supplied. Category means are transformed with F before weighting. Exact sense-specific IPM is not asserted. Old aggregate constraints and source evidence are kept separately. Conflict routes revert to an unresolved F interval and report proofs. The selection gate compares strict bounds for distinct lexical IDs, preserves all scopes and distinguishes documented, finite admitted and captured finite winners. No claim is made that the captured frontier is exhaustive. `pending` lists competing models rather than discarding memberships. Owner pending scopes are tracked separately (39 additional). The supplied arithmetic helpers calculate P and finite top-five possibilities and affix sum-before-F, but actual A judgments, complete affix samples and global horizon are not supplied in this snapshot. No final P sample or global representative is certified. This run does not replace the canonical stage 6.4.3 model registry.

`receipt.json` records per-language metrics, every source status, checksums and scope counts. Verified result: 14,440 lexemes, 56,650 lexeme-source intervals, 1,335 positive lexical floors, zero legacy-F-only profiles, zero conflicts, 527 documented winners, 243 admitted finite winners, 106 captured finite winners (nested subsets, not additive); 2,393 admitted scopes plus 39 owner proposals still lack confirmed model links. A count of bounded comparisons is not a count of eliminated lexemes. Two independent full raw-source runs produced the same SQLite SHA256, `c224b3acac9768568b956ba8a790904539c9d23286305c58766daaf47150bfbe`. SQLite integrity and foreign keys pass. 17 new unit tests and 240 prior focused regression tests passed locally.

## Limitations

The raw lists are mostly not typed by lexical identity. There are no point F values under the current proof policy; exact lexical evidence and source coverage limits are necessary for stronger bounds. This is a conservative full pass over the current retained lexical census, not proof of global coverage. Stage 6.4.2 is frozen; no membership is changed. The stage-only code does not change the shared npm engine or production deployment. Future validated data can be replayed automatically; P/affix selection and global closure remain separate evidence gates. Prior scripts and their original sources are retained for rollback.
