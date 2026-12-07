# V43: optional documentary evidence for old untyped origin records

Main view: 86 optional reading provenance links (66 EN, 20 DE); nine DE rows are only pointers to existing published evidence, not newly discovered support. Conditional: 60 (49 EN, 11 DE); two DE rows are pointers only. Counts are individual model/source-lane links, not unique spellings or resolved bare lexical identities. Each view retains two case-specific historical outside-scope source locators, not an assignment from an anonymous source to a typed comparator. No original rank roles, IPM, POS fields, lexeme identities, frequencies, memberships, model labels or validation rows were mutated.

Use source roles as optional documentation only, with distinct typed source article and bare comparison stored separately. Both an earlier exact prior source role and its independently typed peer remain intact. Searching or categorizing references without a dictionary footprint does not change admissibility, and ambiguity is never a negative judgment.

Run `apply_v43_bare_optional_documentary_scope.py --root [task root] --lane {less,cond} --prev [exact V42 SQLite] --out [SQLite]`. The older source archive and GNU GCIDE are pinned exactly; place public GNU GCIDE 0.54 original SHA-256 `22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42` under `national/v43-proof/`. Kaikki raw rows use English and German Wiktionary evidence credited to contributors, CC BY-SA. Exact original German source-document footprints are listed in the URL/SHA manifest for recovery by `restore_v40_historical_sources.py`, or use the unchanged archived source cache. The full Duden article HTML is not redistributed.

Independent all-table proof confinement, original-state six-language test, three related tests and both byte-identical repeat builds passed. No production deployment and no completion claim.

## V44: English exact historical parent reading

On the exact V43 SQLite pair, independently checked 73 typed comparator roles across the two database projections: 49 have a scoped documentary witness, 24 remain explicitly held. The count is per projection/model/reading, not unique headwords; further senses are deliberately open. No membership, POS, frequency, ranking, historical protection, outside or normative data changed. Independent all-table audit proves the original 104/113 tables are unchanged; six-language audit and byte-identical repeats are in `v44`.

Reproduce: stage `v44/*.jsonl.gz` in the `national/v44-proof/` directory, fetch the exact original headers/editions specified in `primary-source-recovery-list.json` into `national/v44-proof/source`, and stage GNU GCIDE 0.54 (`https://ftp.gnu.org/gnu/gcide/gcide-0.54.tar.xz`, pinned inside the script) at `national/v44-proof/gcide-0.54.tar.xz`. Use the original V43 databases and existing original ET11, sealed English source and queues, then run `apply_v44_parent_reading_disambiguation.py --root DIR --prev ORIGINAL.sqlite --out RESULT.sqlite --lane less` and independently for `cond`. If a mutable original published web page no longer matches the original hash, do not claim independent proof reconstruction from new bytes; verify against a retained original source image or apply the separate exact checkpoint delta when available.

These are continuation checkpoints; none constitutes national or global acceptance.
