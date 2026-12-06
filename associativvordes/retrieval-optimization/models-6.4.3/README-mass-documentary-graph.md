# Stage 6.4.3 — exact-source graph batch, 2026-12-06

Experimental overlay only. Frozen 6.4.2 decisions, IPM, protected records and production unchanged. 213 bindings added (157 distinct lexemes), 6,459 total; 3,095 models, 511 working representatives, 251 finite admitted-pool winners, 108 captured-frontier winners, zero global certificates. The 1,781 ordinary unbound admitted scopes, 36 special residuals and 39 owner-pending models are retained. The source graph has 361 unlocated exact readings, 1,324 historical-review holds and 96 unresolved parent-component dependencies. Editorial rules are explicit, scoped and auditable; they are not generalized suffix heuristics. The new rules include 27 reviewed historical parents, 22 direct lexical suffix bindings, 10 reviewed donor bindings and 2 exact pivot bindings; 152 serial links are then propagated.

Input index: `Interal_643_reviewed_anchor_graph.zip`, result2/index.sqlite. Base: effective-index.sqlite from owner base integration. Frequency: result-v2/frequency.sqlite from automatic frequency package. Pinned work tree: prior replay 7c5328626f8b04498b117f6a3fa0627bda3fa9d9 plus previous graph scripts. Source evidence: existing 6.4.2 source journal, exact archive artifact 15334035661, native article cache from serial graph checkpoint, classical Lewis & Short artifact 15962957631, Spanish supplement artifact 15964302133 (included). Supplement workflow 771cd59bd1d199d68e620dea19807562658bfa6a passed; earlier locator-schema failure was corrected. All input hashes enforced by scripts. See receipts and logs. Dictionary material retains original provenance and applicable licenses.

Replay (substitute actual paths):

```
PYTHONPATH="$WORK" python batch_documentary_graph.py --index "$INDEX" --queue "$QUEUE" --base "$BASE" --archive "$ARCHIVE" --cache "$CACHE" --source "$SOURCE" --work "$WORK" --latin "$LATIN" --supplement "$SUPPLEMENT" --evidence "$SOURCE/stage642-intake-followup-evidence.jsonl.gz" "$SOURCE/stage642-intake-additional-evidence.jsonl.gz" --review-parents --out graph
PYTHONPATH="$WORK" python apply_batch_delta.py --index "$INDEX" --queue "$QUEUE" --base "$BASE" --frequency "$FREQUENCY" --work "$WORK" --delta graph/batch-delta.jsonl.gz --out result
python -m unittest -q test_mass_documentary_graph
```

The 265 existing regression tests and 6 new source/rule tests passed locally. Two independent applications produce identical SQLite and rank output. No full npm test (experimental Python overlay only); no global closure claim. Original scopes remain authoritative, including owner decisions. Do not treat finite winners as global certificates. The remaining graph queue is included in full.
