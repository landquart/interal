# Stage 6.1 consolidated proposal store

This closes the technical consolidation of the measured source-native experiment. Scientific acceptance is blocked. No production or frozen algorithm changes.

The exact locally tested assembler and independent portable verifier are `assemble.py` and `verify_store.py`. See `consolidated-source-receipt.json` for hashes, times, tests and large-file manifest. The 439,525,376-byte SQLite database contains 30 tables, all 9,442 source-native candidate occurrences, raw retained documentary evidence, 9,825 spelling-conditional profiles, 38,742 individual source observations, and 2,680,490 capture pairs on the fixed 75 working-register queries. The separate discovery-only Wiktextract proposal/edge tables are retained; its working-reference diagnostic table is intentionally excluded. No new normative scope, lexeme identity, semantic proof, membership, model or representative is inferred. All 9,442 queue states are unassessed; A/P remain NULL.

## Reproduce

From the exact prior restored-source package, extract anchors.sqlite, graph.sqlite, glemm-replay/glemm.sqlite, wiki-ru/wiktextract.sqlite and wiki-search/proposals.sqlite to WORK_DIR. Extract the pinned seven frequency archives from the prior recovery package to ARCHIVES_DIR. The SHA256 values are in assemble.py. Python 3.11+.

    python assemble.py WORK_DIR ARCHIVES_DIR OUTPUT_DIR --stop-after wiki
    python assemble.py WORK_DIR ARCHIVES_DIR OUTPUT_DIR
    python verify_store.py OUTPUT_DIR/source-store.sqlite OUTPUT_DIR/report.json

The first command deliberately exits 75 after committing four phases. The second resumes, revalidating completed source tables by both SQL set differences; rerunning a completed publication rechecks its DB hash and integrity. A clean run and interrupted/recovered run produced byte-identical SQLite files under Python 3.13.5/SQLite 3.46.1. A corrupted completed intermediate source table, missing pinned archive and modified final receipt were rejected. Both publication rename boundaries were recovered. Two initial engineering errors (parent/child insertion order and invalid EXCEPT column counts) were corrected before measured tests; failed checkpoints were preserved separately. The portable verifier independently recalculates all conditional F intervals, reconstructs the original search stream hashes, checks source observations and raw retained Wiktextract record hashes.

Local downloadable package Interal_stage61_consolidated.zip includes database, scripts, receipts, logs, manifest and README. Its exact bytes are pinned in the receipt. Large binaries are not committed; durable remote storage is still unresolved. The original source archives remain required for a new raw-source replay. CI verifies published code and receipt consistency, not the locally generated 439 MB file.

## Scientific status

See normative-input-scope-audit.json. The 24 typed development plans, 20 catalogue entries, 27 candidate morphology entries, 3 accepted cards, 180 working-register headings and 140-family etalon do not establish an exhaustive normative-element denominator. Do not combine counts or convert source-native anchors/legacy routes to normative elements. Original German-edition Wiktextract and historical Kaikki bytes are still missing. Stage 5.5 independent scientific acceptance, exact full normative scope, a general reviewed proof compiler and genuinely independent unseen-family linguistic quality are unresolved. The owner review is closed and must not be repeated or used to tune a closed test. No new thresholds or normative claims. Stage 6.2 is not approved.
