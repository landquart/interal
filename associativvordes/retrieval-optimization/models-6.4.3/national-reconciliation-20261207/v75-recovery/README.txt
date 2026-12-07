Exact V75 SQLite checkpoints from exact V63 databases.
Use sha256sum -c SHA256SUMS before restoring.
For each lane, substitute its filename, input SHA and delta SHA from its create JSON.
From the parent repository folder:
  python3 replay_national_sqlite_page_delta.py restore ORIGINAL_V63.sqlite RESULT_V75.sqlite v75-recovery/LANE.delta.gz --expected-delta-sha256 EXACT_DELTA_SHA256
Both rebuilt files match independent V75 output byte-for-byte, and SQLite validation passed. This is a rollback/replay checkpoint, not evidence that the whole index is complete.
