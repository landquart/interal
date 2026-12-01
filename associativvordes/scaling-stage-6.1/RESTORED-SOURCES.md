# Restored source overlay (2026-12-01)

The owner supplied exact original GLeMM and Russian-edition Wiktextract archives again. Their pins match stage 5.5. This run scanned both whole sources and retained native evidence, without deriving membership from a spelling match.

Run from the stage directory, Python 3.11+:
    
    python wiktextract_index.py ORIGINAL_RU_WIKTEXTRACT.gz anchors.sqlite wiki-ru
    python glemm_join.py ORIGINAL_GLEMM.zip anchors.sqlite glemm-replay

Both scripts use transactional checkpoints and publish the completed DB only after verification. Repeat the same command with the same inputs to resume; keep the prior version for rollback. Wiktextract records include original line, decompressed byte offset, length and raw SHA256. Unmatched payloads are retrieved from the pinned original gzip, matched payloads are retained verbatim. Source sense slots and spelling/POS carriers are not canonical senses/lexemes. GLeMM retains exact native bytes and native source/line/endpoint, with no inferred relation direction. Scope includes all six control languages.

Measured local replay: Wiktextract 2,737,018 physical rows, 725,193 control-language source records, 898,661 source sense slots, 4,571 retained raw records, 5,239 links; GLeMM 2,802,615 native rows, 105,244 retained observations, 134,931 links. Across the 9,442 candidate occurrences, 7,302 have at least one spelling-level source proposal from Wiktextract, GLeMM or Vasmer. All new membership decisions remain unassessed. Both interruption/recovery tests produced byte-identical databases, including bidirectional SQL set checks over all tables. Tampered published receipts were rejected. The parallel test exceeded the execution limit and was completed via a separate resume invocation; elapsed times for the entire interrupted sequence are not available. See restored-source-receipt.json.

The two original source archives and generated DBs are retained as local/downloadable data; durable remote storage of the binaries remains unresolved. The German-edition Wiktextract archive and historical Kaikki snapshot were not available during this run. Full normative denominator and independent membership/model/representative metrics remain unknown. No promotion or production switch. The source overlay improves evidentiary access only; no scientific release or stage 6.2 approval is asserted.

## Additional source-only retrieval diagnostic

Run:

    python wiki_derived_search.py ORIGINAL_RU_WIKTEXTRACT.gz graph.sqlite wiki-ru/wiktextract.sqlite REVIEW13.docx ARCHIVES_DIR wiki-search

The full source-derived channel retained all 77,251 slots and 31,352 query-spelling pairs; 144,254 combined dictionary proposals. The frequency+EtymDB baseline for this exact diagnostic excludes the earlier GLeMM direct-pair contribution. The working 5,992-carrier reference was opened only after source-only proposals were committed. Retrieval counts 4,424 / 4,631 / 4,644 / 4,644 for frequency / +EtymDB / +dictionary literal / +derived. The 13 recovered carriers are not an independent quality gain, and direct derived edges add no further matches. Preserve the negative result and the exact native evidence. The diagnostic can repeat after completed publication; interrupted partial files are retained and require a fresh output directory (no intermediate resume implemented for this additional search). No change to frozen membership engine or numerical criteria.

CI checks published script hashes and receipt consistency. It cannot replay the owner archives without durable remote storage. Original raw archive replay and interruption tests were local. See wiki-search-receipt.json.
