# Stage 6.4.3: shared lexical-head frequency constraints and ambiguity audit

Two separate development projections from locked predecessor SQLite files. No family membership, formative binding, owner decision, source roster, observed spelling frequency, or calculation formula is changed. The less-conditional predecessor is the original-source-envelope closeout; the conditional predecessor includes the WaC normalization envelopes, dictionary-supported surface floors and targeted three-source assumptions. No conditional bounds have been moved into the less-conditional branch.

## Result

The complete six locked dictionary inventories identify 79 candidate groups of archive IDs. 76 share an exact sense slot in the same attested dictionary article, with no contradictory resolved head in another edition. Only those 76 groups are used. Their source-specific lexical (not sense-specific) constraints are intersected, not summed. 13 transferred lexical points have matching predecessor donor points in each projection. Separate IDs and membership history are preserved.

| Main rank | Less-conditional | Conditional |
| --- | ---: | ---: |
| Documented models | 3715 | 3715 |
| Unique documented representative | 2492 | 2631 |
| Unique within documented and currently recorded competitor pool | 1669 | 1845 |
| Overlap among confirmed candidates | 1222 | 1083 |
| No confirmed candidate | 1 | 1 |
| Newly resolved documented/recorded choices | 2 | 3 |
| Tightened source pairs | 16 | 26 |
| Lexical points | 9839 | 9839 |
| Unknown upper source bounds | 4060 | 3270 |

New choices in the less-conditional lane: German interaktiv for inter/native-compound:aktiv, signifikant for sign/latin-pivot:significo. Conditional lane additionally Spanish interrumpir for inter/latin-pivot:interrumpo. Each is unique in the documented and currently recorded pool, not globally certified. No earlier unique representative changes.

Two runs per projection yield 8 identical output file hashes each. Twelve tests pass. Independent audit checks all 56,650 source pairs, 14,440 lexemes and 7,431 model ranks per projection.

## Why more repetitions cannot certify an exact answer from the stored intervals

The diagnostic witness exports compute two possible source-IPM vectors within the recorded continuous constraints, with different maximizing candidates. These are mathematical alternatives, NOT observed corpus frequencies, NOT assigned IPM, and NOT a claim of joint realizability in the original corpora. They do not prove that new source evidence cannot resolve a case. In the conditional projection 1,051 overlapping models with distinct spellings have two different unique interval-compatible maxima, and 32 have repeated spellings requiring joint allocation. The less-conditional projection has 1,186 and 36 respectively. The empty model serv/fr/-iette still has no admitted representative. Unclosed candidate coverage is a separate obstacle.

Example: Agent, Agentur, stage643:model:ag:de:latin-pivot:agens. Agent has F=[11.927890951,56.147688763], Agentur F=[50.322912551,50.322912551]. Both maxima are supported as mathematical alternatives by the same stored IPM intervals. The precise counterexample is in each ambiguity-witness export. Arbitrary midpoint, forced zero, assigning all homograph counts to one head, or selecting the higher interval endpoint would introduce an unapproved rule.

## Replay

Python 3; use the six previously locked dictionary artifacts from run 47696232811 (receipts and SHA-256 values included in proof/receipt.json). The full input SQLite files are in the previous source-envelope closeout and targeted three-source archives. External ledger digests and input locks are in apply_shared.py and receipts. Raw dictionary dumps are not redistributed. The source scripts and output SQLite snapshots in this package are complete for this particular replay.

```
python -m unittest -v test_shared
python shared_heads.py --index CONDITIONAL_INPUT --dictionary-artifacts COMPLETE_ARTIFACTS --out proof-replay
python apply_shared.py --index LESS_CONDITIONAL_INPUT --external LESS_CONDITIONAL_EXTERNAL --proof proof-replay --lane less_conditional --out less-replay
python apply_shared.py --index CONDITIONAL_INPUT --external CONDITIONAL_EXTERNAL --proof proof-replay --lane conditional --out cond-replay
python audit_shared.py --base LESS_CONDITIONAL_INPUT --external LESS_CONDITIONAL_EXTERNAL --result less-replay --lane less_conditional --out audit-less-replay
python audit_shared.py --base CONDITIONAL_INPUT --external CONDITIONAL_EXTERNAL --result cond-replay --lane conditional --out audit-cond-replay
```

No production change, global certification or claim of stage completion. All earlier evidence and conditional scope remain available. Full final choice needs source-specific lexical or token-context evidence and closure of candidate membership coverage; further computation alone cannot supply absent observations. Do not call these diagnostic hypothetical vectors observations.
