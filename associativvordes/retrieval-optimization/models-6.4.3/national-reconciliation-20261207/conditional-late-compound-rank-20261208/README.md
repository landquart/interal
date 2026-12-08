# Stage 6.4.3: reconcile scoped English noun-compound comparisons
The preceding conditional package left eleven dated source readings open
because their exact comparison records were attached to other current or
retired models. The source claims are identical; this pass reconciles only
their comparison records, not membership, observations, archived decisions,
existing bindings or certification. Six live comparisons move to documented
heads; five old comparisons are restored from the retired model only after
identical bounds are confirmed in both original rank mirrors. Every record
retains its numeric payload. The current two mirrors are checked and updated
together. The existing V163 ranking formula is recovered by SHA-pinned AST
extraction, not rewritten. All pre-existing SQLite tables are independently
compared; only the 12 relevant rank models may change.

For replay, use Python 3.13/SQLite 3.46.1 and the preceding conditional
package's exact SQLite and final-remaining.jsonl.gz. The prior pinned
national-reconciliation V163 replay package contains v163/integrate163.py;
the expected hash is in reconcile.py. Run reconcile.py with --base, --queue,
--v163-script, --output and --audit pointing to the generated database, then
queue_after.py with the original queue, audit JSON and output queue. The page
delta gives an alternative byte-identical replay. This changes neither primary
V181 nor production.
