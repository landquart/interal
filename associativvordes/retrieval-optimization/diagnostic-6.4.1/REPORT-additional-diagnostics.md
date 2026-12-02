# 6.4.1 — additional diagnostics and scope reconciliation

Starting SHA: 02cab0f07ed4ebc6233e12d8022521c4fdfdfce6.
Six restored input checksums match the existing receipt. The previous registry, archive ledger, source locators, and membership IDs remain unchanged. The late audit of 567 records was not recovered. Direct materialization of the original project Stage 02/1.1 and raw dictionary dumps was denied, so this continuation does not claim a fresh full-source scan.

## Measured coverage

The registered development projection contains 7,108 archive rows (543 additional unregistered development rows remain outside this metric). The original four spelling-route layers return 6,308 rows, leaving 800. The prior EtymDB, full-edition and owner-route experiments collectively provided access to 6,432 of 7,108. Archive reconciliation separately finds 660 prior Stage 02 confirmation records, 81 already-approved owner routes, 13 later exclusions, 1 frequency-only hold and 45 provisional Stage 1.1 evidence records. The 7,049/7,108 archive-access count, or 7,094 including provisional evidence, is not independent algorithmic recall. Historical confirmed labels are not treated as fresh owner decisions.

A full exact-scope scan over all 7,108 rows finds 14 current exclusions, including French donation in da (et11:membership:3424), a baseline spelling hit that was invisible to the miss-only exclusion audit. There are 15 exclusions in the snapshot overall. The nonexcluded archival denominator is 7,094; baseline nonexcluded spelling hits are 6,307. This is a diagnostic denominator, not a relabeling of scientific gold. The frozen projection is preserved.

The experimental lookup now exposes exact owner decision records and resolves authority only for the supplied family, language, word, lexeme and sense. Exclusion takes priority over an archival label without suppressing a spelling candidate or transferring the exclusion to other senses/families. Query/family correspondence was checked on all registered development rows. The new exact-scope regression tests cover both an already-retrieved exclusion and an archival status that must not become a current owner approval.

## Additional alternatives

Owner-decision graph seeding: 88 existing eligible entries, 15 matching graph nodes, 73 absent. The exact-article one-edge and transitive variants yielded 0 novel pairs. Headword one-edge yielded 9 (EN 7, DE 1, IT 1); headword transitive yielded 10 (EN 8, DE 1, IT 1). All four recovered 0 development misses. Total local run 2.701572 s, peak RSS 405108 KiB.

Historical alias and paradigm seeding: 31 unambiguous documented former labels; cur excluded from this experiment because it collides with an active other family. Checked the pinned cache of 84,296 historical articles and previously retained paradigms. Exact historical title (2 seeds), explicit root annotation (0), and paradigm (8) each gave 0 novel pairs, 0 development hits. Total local run 4.611459 s. The historical cache is development-derived and is not an independent full-source test.

All seven variants rejected for lack of development gain. No new memberships, no removed baseline candidates, no known excluded spelling overlaps among novel pairs. Linguistic false positives among those candidates are unmeasured, not zero. No independent test labels used. All historical aliases remain documentary search hypotheses, not manufactured allomorphs.

Reproduction: python owner_anchor_experiment.py --inputs INPUTS --output RESULTS/owner ; python alias_anchor_experiment.py --inputs INPUTS --provenance1 Interal_6.4_final_provenance_1.zip --provenance2 Interal_6.4_final_provenance_2.zip --output RESULTS/alias ; python audit_owner_scope.py --inputs INPUTS --output RESULTS/owner-scope-audit.json. Inputs are the pinned base.sqlite, chain.sqlite, glemm.sqlite and frozen.jsonl.gz described in prior receipts. Experiment summaries are in additional-experiments-receipt.json.

## Acceptance

All 800 original misses have documentary disposition records, not necessarily independently verified linguistic reasons. In particular 45 provisional archival records need source-level verification; 660 historical confirmations need appropriate authority/source interpretation, and 73 missing owner graph anchors were not repaired by the rejected variants. Maximum attainable coverage, scientific precision and absence of linguistic regressions on unreviewed candidates have not been established. Stage 6.4.1 scientific acceptance remains false. No changes to production, thresholds, models or membership labels.
