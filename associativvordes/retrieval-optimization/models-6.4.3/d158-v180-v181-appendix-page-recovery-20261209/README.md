# V180/V181 appendix-table recovery without the missing full database

Apply the verifier to the exact original V180 and V181 replay ZIPs. It checks the original compressed delta SHA-256 values, overlays the available pages, reads the appendix table roots from actual reachable SQLite catalog pages, and extracts rows independently using both SQLite and the page structures. No guessed pages from another database are used.

```sh
python3 replay.py Interal_V180_replay.zip Interal_V181_replay.zip ./new-recovery-output
```

All ten appendices are complete. All 551 exact residual records match the original worklist as a multiset; all 50 original V181 new proofs match in sequence. Two separate output builds were byte-identical in the same engine, and the portable SQLite passed integrity_check.

The recovered-only SQLite is **not the original catalog**. The unchanged historical pages, active registry/canonical memberships, owner tables and full frequency/rank state are not certified by this recovery. The original base is still needed where those tables are required. No index change or new membership. This does not open a new lane or replace the verified 44-record worklist.
