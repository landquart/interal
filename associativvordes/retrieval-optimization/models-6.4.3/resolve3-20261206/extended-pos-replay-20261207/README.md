# Stage 6.4.3 — exact-locator original POS replay

Continuation of b50f1d3 and 21028ec. Both preceding SQLite snapshots were restored byte-for-byte; the exact input and external-ledger hashes are pinned in apply_extended.py. Extend the existing French/Russian POS extractor to recognize verified recipient-reuse and stage642 intake locators, checking raw dictionary hash, edition hash, original line, POS, sense slot and identity. The two replays produced identical proof streams (86 proposals); all 86 are applied in each projection, 82 lexical points and 4 upper caps, in French Lexique and LeXiK. No sense-specific or token-context frequency claim. Russian proposals incompatible with earlier bounds remain held by the extraction gate. No membership, binding identity, owner decision, source observation, or frequency formula changes.

| Main rank | Previous less | Updated less | Previous conditional | Updated conditional |
|---|---:|---:|---:|---:|
| Documented models |3715|3715|3715|3715|
| Unique documented representative |2492|2499|2631|2638|
| Unique within documented and recorded competitor pool |1669|1671|1845|1847|
| Documented overlap |1222|1215|1083|1076|
| No confirmed candidate |1|1|1|1|
| Lexical points |9839|9921|9839|9921|

22 local tests passed; two runs per projection gave seven identical output hashes each. Independent audit verified 56,650 source pairs, 14,440 lexemes, 7,431 rank records per projection, original tagged rows and source locks, all earlier points, and common-head equality. The empty model serv/fr/-iette remains empty: serviette is present only as an archive scope, not as an admitted membership. The 21028ec evidence packet is preserved; do not infer admission from the frequency observation. The updated conditional audit exhibits two mathematically possible unique maxima for 1,044 models, and 32 remaining repeated-spelling groups require joint allocation. These witnesses are not observed corpus frequencies. Unclosed candidate coverage is a separate issue. No stage-completion claim; no production promotion.

## Replay

Python 3; use the six previously locked complete dictionary inventories and the four original French/Russian tagged tables, the two shared-head input databases, and corresponding external-spelling-bound ledgers.

```
python -m unittest -v test_extended test_shared
python extend_pos.py --index INPUT --dictionary-artifacts DICT --raw RAW --out PROOF
python apply_extended.py --index INPUT --external EXTERNAL --proofs PROOF --out RESULT --lane less
python audit_extended.py --base INPUT --external EXTERNAL --result RESULT --out AUDIT --lane less
```

Repeat with lane `cond` and the respective locked inputs. The local package includes both updated SQLite snapshots, proof streams and audits. Original publisher files are not redistributed. The source lists and earlier snapshots remain unchanged.
