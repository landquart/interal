# Stage 6.4.3 — original source envelope replay and full recorded-model disposition

Research snapshot; no production switch. Input: `Interal_643_frequency_completion_20261207.zip`, index SHA-256 `430af577718bbcbc6bdc3f3ee26b2b350ce959f04d107e0f560bae3625a8b337` (prior commit `80ba33496f59292b14bd0815da386b12da313009`). No membership, model identity, owner decision, lower IPM or lexical point IPM changed. All calculations use the existing F transform, source roster and category weights.

## Evidence and scope

Eight full historical subtitle transformations replay byte-exact to their archived uncleaned hashes. Three historical original lemma tables (dlexDB, frWaC, itWaC) reconcile against their recorded provenance. All raw ceilings cover the frozen recorded spelling and normalization preimages, not an unattested alternative spelling, individual lexical sense, or globally complete token-level annotation. An absent key in the reconstructed original normalization inventory yields zero only in that recorded representation; no blanket rule assigns zero to absent entries in unknown/truncated approved lists. Original lemma rows/approved rows and counts are preserved in source packets. This is a conservative conditional research projection; it is not acceptance of new source coverage or membership.

BNC original surface file was recovered, but cannot provide full lemma caps without exact historical transformation. English and German WaC originals passed historical file/body hashes but did not reproduce the approved normalization (see held receipts). CORPES original retrieval failed. Russian subtitle original and historical lemmatizer files recovered, but exact full historical reproduction is not established; no new Russian subtitle cap transferred. Other unknown coverage and homonym allocations remain unresolved. No new corpora approved.

## Results

56,650 source pairs / 14,440 lexemes; 3,587 narrowed source intervals (1,764 previously unknown upper bounds); 4,060 unknown upper bounds remain. 9,826 lexical points unchanged. Main rank: 2,490 unique among documented members; 1,224 multiple possible, one empty. 1,667 are strict against recorded competitors, 806 have surviving recorded competitors, 17 require recorded coverage recheck. The working projection has 3,716 models including 2,491 documented unique. All 7,431 main/working model dispositions are exported. The 1,224 overlaps consist of 492 with an unknown upper source and 732 with finite interval overlap. Each ledger gives surviving candidates and source intervals; envelope witnesses show why the *stored intervals* do not force a winner, not that every extremal assignment is a real corpus distribution. No globally complete candidate inventory claimed, and stage_completed=false. All 10 new tests pass, independent audit passes, and all 7 result file hashes match on two reruns.

## Reproduction

Use `original_caps.py` with the pinned previous SQLite, approved lists root, external spelling ledger from previous archive, original raw corpus folder, historical receipt folder, and original subtitle folder. `--mode subtitle` and `--mode native` produce cap packets; `--mode wac-ende` produces a held diagnostic receipt (not applied). Subtitle inputs from GitHub Actions run 47705623440, artifacts 16011510211, 16011370674, 16010882178, 16010873212, 16010803232, 16009844639; WaC/dlex originals from prior locked provenance. BNC/deWaC/UKWaC original recovery run 47705762663, artifacts 16009954463, 16010219617, 16010188686. All applied source packets and historical pins are included. Original source bytes are not redistributed. The source scanner requires Python 3 and libarchive for 7z. Replay the final database from the frozen source packets with:

```
python -m unittest -v test_final
python finalize.py --index /path/to/previous/index.sqlite --external /path/to/previous/external-spelling-bounds.jsonl.gz --caps subtitle-bounds native-bounds --out final-result
python audit_final.py /path/to/previous/index.sqlite final-result
```

The full resulting SQLite and rank ledgers are delivered in the companion archive. All source/derived output hashes are recorded in receipts. Global stage completion is blocked by actual unresolved frequency/candidate evidence; the recorded-scope dispositions are complete, but not a proof of absolute undecidability or a substitute for missing evidence.
