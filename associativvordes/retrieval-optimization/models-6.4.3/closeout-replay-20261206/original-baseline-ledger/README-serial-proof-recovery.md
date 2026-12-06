# Exact historical 6.4.3 baseline recovery

This is verification of the **original** reviewed checkpoint, not a 6.4.3 closeout or a production migration. Recovery uses fixed inputs and published programs, not a fresh linguistic review. The byte-for-byte result contains 6,495 bindings, 3,111 models, 39 owner resolutions, 36 protected residual records, and 670 original evidence events.

## Verify the historical proof sidecar

Join the numerically ordered parts **as bytes** and compare SHA-256 before decompression:

- exact later suffix: 248 events / 228,083 bytes / `2cccdc949217e191ceddb5436c3f370a3596d1bdb5967f31a2ae668d5ca76390`
- exact serial graph: 26 events / 16,697 bytes / `62f7a6dbe9de09b10295bff4c98e184667637bec8a6d3f699c0c62ba8aad4adf`

Run `verify_original_serial_provenance.py --projection ../serial-graph-manifest.json.gz.b64.txt --suffix SUFFIX_GZIP --graph GRAPH_GZIP` from the closeout directory. Optionally add `--original ORIGINAL_GRAPH_INDEX` to verify exact original serialized ledger bodies and `--current REPLAY_INDEX` to verify the current bindings without changing the database. The 274 published proof records expand a deliberately compact historical membership projection. They do not add membership or a binding.

## Reproduce the complete original checkpoint

Use Python **3.13.5**, SQLite **3.46.1**, e.g. the tested `/usr/bin/python3`. Python 3.12.16 with SQLite 3.53.1 produced the same 248 identities but different database and gzip bytes; do not treat these as canonical hashes.

Let `P` point to the unchanged models-6.4.3 program directory, `R` the restored work tree described in the original receipts, `D` a new input directory and `O` an empty output directory. Original programs and packets: `README-serial-graph.md`, `README-reviewed-anchor.md`, `README-mass-documentary-graph.md`, and `README-owner-model-review.md`. Original code can additionally be checked against the Git blob locks in the serial code transport. These SQLite input files must match:

| Relative path in R | SHA-256 |
| --- | --- |
| Interal_643_IPM_integrated/result/index-with-ipm.sqlite | `3c06ca8e9b142f756f07040b41b7d246e566ad7e74cf67e06e4c6a29601fd58c` |
| Interal_6.4_owner_batch_applied/effective-index.sqlite | `dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1` |
| Interal_643_automatic_frequency/result/frequency.sqlite | `c224b3acac9768568b956ba8a790904539c9d23286305c58766daaf47150bfbe` |

Extract the three `stage642-intake-followup-{evidence,memberships,decisions}.jsonl.gz` into `D/source` from the original 6.4.2 fixed intake archive `Interal_6.4.2_recovered_intake_adjudication_20261204.tar.xz` (archive SHA-256 `a482a05953d4f0688dd47a24575f67dfc1415628a744807fbe9fe140397e6d5d`; file SHA-256 locks in `propagate_confirmed_suffix_models.py`). Retrieve the original GitHub Actions captures into `D/gh-ID.zip`:

| Capture | ID |
| --- | ---: |
| Fixed archive rows | 15334035661 |
| German dictionary | 15888987561 |
| English dictionary | 15888429424 |
| Spanish dictionary | 15887999011 |
| French dictionary | 15890127675 |
| Italian dictionary | 15889828879 |
| Russian dictionary | 15889247612 |

Run `bash replay_original_6495.sh "$P" "$R" "$D" "$O" ./inspect_routes_github_archives.py`. The latter performs exact byte validation on each dictionary line against the original source pins. The wrapper validates each critical stage against its published original SHA-256. Result is `O/owner6495/index.sqlite`, SHA-256 `d1ed30d8945b064d2f6ce25c4de66bb0a7ab4f3c9294877fdfb6d64fd994bbaf`; rank `555cc287ce5b8dd48dc5f5869fc0b7e4ab71e94e49d61b482c506094728f79d4`; queue `a28ce029e8857a38ecad7c9425994430d682f2beb8d98046fd7672fa431b95d0`.

## Verify preservation in a later replay

Run:
```sh
python3 compare_original_6495.py --base "$O/owner6495/index.sqlite" \
    --current "$NEW_EXPERIMENTAL_INDEX" --projection "$P/serial-graph-manifest.json.gz.b64.txt"
```

The comparator checks all baseline identity tuples, model assignments, owner resolutions and protected rows. Original membership payloads must be retained directly or match the exact frozen projection and authenticated original bodies. Every changed baseline F interval must be contained in the original interval and have new typed corpus-source evidence. Optional `--ledger-out ORIGINAL_LEDGER.jsonl.gz` writes the complete ordered baseline event ledger, preserving the original SQLite `seq` and the literal `payload` string; SHA-256 `a0e05d5e0fcde1dc61b834745c796b70b31a6faffc5cd4c63e84bf2a08cafe55` with the tested runtime. An archival ledger is not an increment and must not be re-applied as such.
