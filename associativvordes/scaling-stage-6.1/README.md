# Stage 6.1: archive-scale engineering diagnostic

Owner review at stage 5.5 is complete; preserve the decisions in owner-decisions.json. No re-adjudication requested. This branch is an experimental engineering checkpoint, not a production release or completed 1% full-space build. The frozen algorithm is unchanged.

## Reproduce

Download GitHub Actions artifacts 15426496011 and 15464612577 by their IDs, not by a mutable name. Run Python 3.11+:

    python associativvordes/scaling-stage-6.1/replay.py base.zip delta.zip archive.sqlite --fraction 100 --interrupt 5
    python associativvordes/scaling-stage-6.1/replay.py base.zip delta.zip archive.sqlite --fraction 100
    python associativvordes/scaling-stage-6.1/test_replay.py base.zip delta.zip test-output

The SQLite database is a reproducible archive overlay, not a new confirmed family index. The test runner requires an empty output directory. Each whole element is committed transactionally, including all six languages, original locator rows, base scopes and delta scopes. Exact source SHA-256 pins, bidirectional set checks and primary keys enforce losslessness. Corruption or missing sources fail closed. Resume by rerunning against the same DB. Rollback by retaining the older version or starting a separate checkpoint; do not shrink a populated checkpoint. The integer percentage flag is ONLY a nested prefix of the 24 recovered element IDs. One unit is 4.17% of these 24, not 1% of future full processing. Larger batches change no linguistic thresholds.

The new replay reads 1,440,030 candidate keys and 1,655,064 provenance rows. Only 151 archived scoped decisions exist, three in working status. These are not 1,440,030 verified memberships. See manifest.json for exact census, timings, and unavailable measurements. Large binary databases are regenerated from pinned artifacts instead of adding them to Git. Archive expiry is a persistence risk; durable storage of the exact source bytes is still required.

## Acceptance

Technical replay passed locally, including repeat, reverse and resume; a new CI run must verify the exact commit. The input coverage, full denominator, representativeness and unseen-family linguistic quality are not yet established. No numerical precision, recall or F1 is inferred from exact archive copying. New owner decisions are recorded separately and require exact-scope integration, not another owner review. The previous technical CI run 46602243521 passed including npm test, but its report preceded these decisions. No generic extrapolation from copying throughput to semantic/model inference or full-index disk footprint is defensible.
