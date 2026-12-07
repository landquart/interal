# V43: optional documentary evidence for old untyped origin records

Main view: 86 optional reading provenance links (66 EN, 20 DE); nine DE rows are only pointers to existing published evidence, not newly discovered support. Conditional: 60 (49 EN, 11 DE); two DE rows are pointers only. Counts are individual model/source-lane links, not unique spellings or resolved bare lexical identities. Each view retains two case-specific historical outside-scope source locators, not an assignment from an anonymous source to a typed comparator. No original rank roles, IPM, POS fields, lexeme identities, frequencies, memberships, model labels or validation rows were mutated.

Use source roles as optional documentation only, with distinct typed source article and bare comparison stored separately. Both an earlier exact prior source role and its independently typed peer remain intact. Searching or categorizing references without a dictionary footprint does not change admissibility, and ambiguity is never a negative judgment.

Run `apply_v43_bare_optional_documentary_scope.py --root [task root] --lane {less,cond} --prev [exact V42 SQLite] --out [SQLite]`. The older source archive and GNU GCIDE are pinned exactly; place public GNU GCIDE 0.54 original SHA-256 `22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42` under `national/v43-proof/`. Kaikki raw rows use English and German Wiktionary evidence credited to contributors, CC BY-SA. Exact original German source-document footprints are listed in the URL/SHA manifest for recovery by `restore_v40_historical_sources.py`, or use the unchanged archived source cache. The full Duden article HTML is not redistributed.

Independent all-table proof confinement, original-state six-language test, three related tests and both byte-identical repeat builds passed. No production deployment and no completion claim.

## V44: English exact historical parent reading

On the exact V43 SQLite pair, independently checked 73 typed comparator roles across the two database projections: 49 have a scoped documentary witness, 24 remain explicitly held. The count is per projection/model/reading, not unique headwords; further senses are deliberately open. No membership, POS, frequency, ranking, historical protection, outside or normative data changed. Independent all-table audit proves the original 104/113 tables are unchanged; six-language audit and byte-identical repeats are in `v44`.

Reproduce: stage `v44/*.jsonl.gz` in the `national/v44-proof/` directory, fetch the exact original headers/editions specified in `primary-source-recovery-list.json` into `national/v44-proof/source`, and stage GNU GCIDE 0.54 (`https://ftp.gnu.org/gnu/gcide/gcide-0.54.tar.xz`, pinned inside the script) at `national/v44-proof/gcide-0.54.tar.xz`. Use the original V43 databases and existing original ET11, sealed English source and queues, then run `apply_v44_parent_reading_disambiguation.py --root DIR --prev ORIGINAL.sqlite --out RESULT.sqlite --lane less` and independently for `cond`. If a mutable original published web page no longer matches the original hash, do not claim independent proof reconstruction from new bytes; verify against a retained original source image or apply the separate exact checkpoint delta when available.

These are continuation checkpoints; none constitutes national or global acceptance.

## Exact SQLite checkpoint recovery from the initial pair (no renewed research)

The 2,951,082-byte combined checkpoint delta restores both complete V44 databases exactly from the two SHA-256-pinned starting files used at revision `d0f591c4af9229902e38e119c0b2849d6386dd5c`. Do not substitute a database from another revision. Confirm both initial file hashes against the respective JSON receipts. This is a byte-exact checkpoint, not a substitute for independent checking of the evidence or proof of task completion.

From this directory, place the initial files elsewhere and use a separate writable restoration directory:

```sh
(cd v44-recovery && sha256sum -c SHA256SUMS)
cat v44-recovery/less.page-delta.gz.part* > less.delta.gz
cat v44-recovery/cond.page-delta.gz.part* > cond.delta.gz
python3 replay_national_sqlite_page_delta.py restore ORIGINAL_LESS.sqlite RESTORED_LESS.sqlite less.delta.gz --expected-delta-sha256 964dd048b9707ed07296477010759e660275a42377572f1c5bb001166301208b
python3 replay_national_sqlite_page_delta.py restore ORIGINAL_COND.sqlite RESTORED_COND.sqlite cond.delta.gz --expected-delta-sha256 5dc3a1eb79c255ad263a1e14f5fa808e0dd61af5b93e0d1b9fae80e878290da5
```

The operation refuses existing output paths or mismatched inputs and applies changes atomically. Both restored databases were compared byte-for-byte to the independent V44 build and each passed SQLite quick and foreign-key checks. Delta reconstruction never calls a network source.

## V46: exact legal, technical and German specialist source positions

On the exact V44 paired databases (V45 published only a recovery kit), V46 records 129 checked model-comparator scopes across both projections: 19 English legal, 63 English science/technology, 16 German specialist, and 31 explicitly held technical reading contrasts. Counts are scoped positions, not unique words: held records are not accepted as proofs. Neither prior tables (105/114) nor memberships, ranks, IPM, validation partition or languages outside EN/DE/RU changed. The new table is a documentary ledger only.

Apply `apply_v46_technical_and_legal_source_roles.py` using the pinned baseline, validated V42 handoff, archived original queues/ET11, the existing sealed EN corpus and GNU GCIDE. Stage the `v46` evidence JSONL.gz files in `national/v46-proof`, original physical files from `primary-source-recovery-list.json` in its `source` child, and use GNU Poppler `pdftotext` for explicitly cited original official PDF pages. English technical external URLs not present in the physical-file manifest are contextual references; the replayable record here is frozen lexicography, exact bound anchor and the checked original Webster contrasts, not a claim that every URL has an independently archived copy. The fresh archival report cross-checks the same 36 residual IDs and 23 archived IDs, retaining exact current ranking links and documenting model versus eligibility/frequency limits without mutating any ranking row.

This checkpoint is not national or global acceptance.

## V47: shared exact institutional, motion/change, locative, spiritual and German specialized cohorts

V47 records 159 precise positions across both projections: 89 proved documentary roles and 70 carefully scoped holds. Only the exact source reading and formation are annotated; other homonyms, current membership/rank/F and source identity outside the recorded typed roles are unchanged. Institutional roles distinguish parliamentary institutions from physical/legal or personal homographs, and written law regarding rented property from unrelated senses. Motion and change explicitly preserve operation versus amount, and do not transfer technical evidence to social movements. Original Greek/Hellenic suffix source references in the English dictionary extraction are not used as a substitute for an English sense check. The locative arrows and religious uses draw on original linguistics papers and the authors' or organization's own publications. German optical lenses are distinguished from the adjective, and the newly documented resonance formation does not replace the independently reviewed spectrum branch.

Stage proof files from `v47` into `national/v47-proof`, exact original pages into its `source` directory according to the original hash manifest, plus V46 exports and previous SQLite pair; apply and audit each lane independently. Both outputs are identical on replay. The large immutable printed lexicon can be reused; the current recovery kit is the earlier V44 base for continuation. This is not acceptance of 6.4.3.

## V48: commercial, material and technical contrast cohorts

Against the exact V47 pair, checked 184 typed comparison positions across the two projections: 74 newly documented scoped positives and 110 retained contrasts or unresolved roles. Prior tables (107/116) are identical, no national or global representative count changes. English roles separate opposite commercial processes, concrete vs figurative applications of sources, textile material vs weaving, and financial versus nonfinancial readings. The Sally/Salvation link documents an altered isolated reading, not an unrestricted exclusion of other homographs, while the legal reservation salvo is not simply equated with the deverbal model. German evidence includes the primary 1903 terminological contrast in physical description and an original scanned patent page; the page render and OCR are independently byte-checked.

Stage the gzipped evidence into `national/v48-proof`, original physical files from `primary-source-recovery-list.json` into `national/v48-proof/source`. The original exact V47 SQLite pair and lane exports, original national/ET11 input and GCIDE edition are required. Execute:

```sh
python3 apply_national_pinned_typed_evidence.py --root DIR --prev ORIGINAL.sqlite --out RESULT.sqlite --lane less --config v48/reviewed-batch-manifest.json --expected-config-sha256 b763ef40dc62a87c51fe22207dd2238895194bfee6d9d1c33c04d5914ed3aadd
```

Replay the conditional projection separately. For the scanned witness use Poppler 170 DPI and Tesseract English page segmentation mode 3, verified by the replay code. Check original exact source body hashes before extracting or rendering. No final acceptance is implied by these documentary additions.

## V49: manifest-driven conceptual, model, comparative terminology and specialist cohorts

Added 70 documentary positions and retained 133 contrasts across 203 typed lane/model/reading positions against V48. Separate V49 proof tables cover shared conceptual and action families, model construction versus abstract patterns and shapes, the noun result of a cause versus the verb to bring about, and German specialized food, scientific and naturalized loanword terminology. The clinical phrase is retained as a contrast because the frozen gloss and the primary lexical usage are not identical; this is not guidance on health. No admission, ranking, frequency or transfer of another meaning is performed for any of the additions.

Replay code now selects exact schemas and input file groups from the hash-pinned manifest without copying a new pipeline per cohort. As before, stage immutable original physical sources and validate exact PDF layout and text encoding before joining them. V49 uses `apply_national_pinned_typed_cohorts.py`, previous exact V48 DBs, previous tested exports, staged `national/v49-proof` including `source`, and reviewed V49 manifest SHA-256 `5379e034d1053d06b756c51f2c425e64dd46cc93ecdccc2dfa9bfd90b0884630`. The two independent output hashes and regression receipts are in `v49`. All previous database tables remain byte-equivalent at the row level. No national or global acceptance is implied.

## V50: temporal, sustaining, and specialized national lexical roles

The V49 pair gains 62 documentary roles and 138 scoped holds across 200 typed lane/model/reading positions. English evidence distinguishes completion from technical surface finishing, legal payment from cessation, and separate course, anatomy, and archaeology senses. German exact physical mobility is separately joined to the movement and place families where each precise route is documented; multiple branch links are not double-counted as words. No prior tables, memberships, ranks, frequency observations, or other languages changed. Both projections passed two independent byte-identical builds, the all-table and six-language audits, and targeted regression tests.

Stage v50 JSONL+manifest in `national/v50-proof`, verified original sources in its `source` child, and the exact V49 database and handoff pair. Use the already-published manifest-driven `apply_national_pinned_typed_cohorts.py` with expected V50 manifest SHA-256 `cd44ad8103bb4bd3e323382c99882897859275a17b9d91a7f510b1bb2d89d1d3`. This is a continuation checkpoint, not acceptance.

## V51: formation, lineage, and recovered physical legacy source routing

Adds 60 documentary and 142 held positions across 202 typed positions on the previous validated V50 database pair. English groups include design and factor formation, education versus measurement, and the distinct nation, nature, movement and lineage branches. German additions are exact independent readings only. No prior table, admission, rank, corpus frequency or production changed. Replay with original V50 databases, lane export hashes, physical sources in `national/v51-proof/source` and approved manifest SHA-256 `24579e48d1eee83666fbd16054885d9c253c0f8692519aa1d07f0d08364898a0`.

Separately, `recover_grouped_external_origins.py` reproduces the older exact grouped outside-observation provenance for 786 bare comparison positions per projection. It uses three original pinned historic graph files and the original frozen English/German/Russian file bytes. Both independent runs reproduced 560 original physical dictionary rows and the exact same ledger; some older slots were aggregates with several different readings, so no raw bare reading was assigned POS or admitted. The legacy German source here reproduces exact old bytes and is not a substitution for the current independently pinned German edition. The full recovered archive raw file can be regenerated; the compact ranked ledger carries line/hash pointers only. `build_recovered_typed_handoff.py` joins those physically replayed sources only to already independently typed current ranking positions: 558 previously undocumented positions in 101 lookup groups (326 can affect the current representative). This is a recommended retrieval queue, not membership/lexeme decisions, frequency assignments or acceptance. Keep older bound ceilings and source-specific POS evidence in their own lanes.

## V52: physically recovered evidence applied to independent typed positions

The selected old English and German articles were recovered exactly, their root-relative links and physically numbered readings replayed, and then connected only to explicitly typed, uniquely addressed current competitors. The 348 newly annotated lane/model/reading positions comprise 184 documentary roles and 164 explicitly held contrasts. Six preexisting exact proofs were reused and skipped by proof hash, not added again. English examples include nation as community rather than country or vague statehood, and the precise literal sense of vacuitous documented through earlier Vacuity; German groups distinguish structures, natural domains, contact, movement, agency and specialist forms by exact meaning and formation. These are source-scoped roles, not promotion to a membership or final global representative.

Place V52 JSONL and manifest in `national/v52-proof` and stage its original `source` children from `primary-source-recovery-list.json`; some public original dictionary OCR excerpts require the stated range and inclusive exact slice. Replay from the verified V51 databases and paired exports using `apply_national_recovered_exact_cohorts.py` and reviewed manifest SHA-256 `f37cbf98a61939e124977ad2a983a853a97f4f70b0c29bd3c67b5c51b9c0e611`. The unmodified original numbered terms in each retained article are checked before adding any note. No bare-rank POS, previously protected decision, frequency or rank value changed. Both projections replayed identically.

## V53: grammatical, model/revision, and German multi-model exact roles

V53 adds 71 documentary positions and retains 108 distinct or unresolved contrasts across 179 exact typed model/lane positions. English grammar and technical usage are kept distinct from semantically different same-spelling base formations: e.g. grammatical voice vs person or treatment, optical/physical vs administrative scopes, and literal manuscript volume versus loudness and abstract measure. German exact formula, terminology, modification and other specialized roles retain their specific part of speech and model.

The separate protected-branch sensitivity audit tests eight exact archival cases in both projections without overriding owner's authorization or filling new frequencies. Three incumbent comparisons are strictly unaffected under the indicated existing-model branch: valuation in both projections and indict in the conditional projection. Seven other current-model comparisons can still affect the recorded order or lack a verified incumbent floor. Hypothetical/unmapped branches are kept explicitly unmapped. This is not a representative certificate or a conclusion about the rest of the model space.

Stage the V53 manifest and JSONL files under `national/v53-proof`, restore original evidence according to its physical-byte and source manifests, and replay with `apply_national_recovered_exact_cohorts.py` from the exact V52 broad snapshots and lane exports. Expected reviewed manifest SHA-256 `60c5b1613e380ae7c659750c5e9d30a4712ab87b4d4ecf8bd32d85d3eec96f6b`. Both projections reproduced and original six-language regression guards passed. No change to prior memberships, frequency, ranking, or production.

## Second byte-exact compact checkpoint: V52

The last published recovery bundle reconstructed V44. The new bundle carries all intervening verified SQLite changes through V52 (the first physically recovered national cohort) from the very same two starting databases. For each lane, see `v52-recovery/*restore.json` for preimage and result SHA-256. Total delta size is 3,705,596 bytes. Verify all shards, concatenate each projection in order, and reconstruct into separately named SQLite outputs:

```sh
(cd v52-recovery && sha256sum -c SHA256SUMS)
cat v52-recovery/less.page-delta.gz.part* > less.delta.gz
cat v52-recovery/cond.page-delta.gz.part* > cond.delta.gz
python3 replay_national_sqlite_page_delta.py restore ORIGINAL_LESS.sqlite RESTORED_LESS.sqlite less.delta.gz --expected-delta-sha256 87ffeb9d4435d44c6a34f9ea35cfc8ed869b09dd32a846cf227ce74f8ecc586c
python3 replay_national_sqlite_page_delta.py restore ORIGINAL_COND.sqlite RESTORED_COND.sqlite cond.delta.gz --expected-delta-sha256 ec75de989e4ad794e3e13a5acc9fcf6580ac0b381820f74d968dba763b7f2c57
```

Verified byte-for-byte against both independent V52 builds plus SQLite structure and foreign-key checks. The new regression suite verifies that corrupt deltas, different preimages and existing output paths are rejected. V53 is a subsequent documentary operation and is not included in this V52 checkpoint. No production changes, no final stage acceptance, and no new method.

## V55: directional, sensory, and captured historical outside roles

The V53 exact data pair (V54 was a recovery-only commit) gains 94 exact typed lane/model/reading positions: 55 documentary and 39 alternate or unresolved. English scope work distinguishes process from its materials/results, physical from figurative and clinical senses, and source-backed movement, reversion and trial branches from deceptively similar words. German scope work distinguishes exact heads in the former grouped frontier while preserving each typed rank reference. Historical German physical article bytes are the pinned original provider files; additional evidence locators distinguish archived web-indexed original text from raw publisher HTML. This distinction is part of the proof and no indexed capture is asserted to be raw HTML. None of the additions changes any preexisting database table, membership, F, rank, corpus or production.

Stage the V55 manifest and JSONL files under `national/v55-proof` and stage the individually pinned publisher or corroborating capture from the separate source manifest (some indexed captures may need the retained evidence cache; do not substitute changed HTML). Reproduce with `apply_national_recovered_exact_cohorts.py`, exact prior V53 databases and paired V53 export receipts, expected V55 manifest SHA-256 `33173e6aa0fe9c018b6dd1e1a4d221fee26ae70b7ac19a2358d51a13b04b3794`. Two independent byte-identical repeats and independent all-table/six-language guards passed. Not final acceptance.

## V56: reading-specific linguistic function, growth/process, and German ancillary branches

The V55 pair gains a scoped documentary table with 138 positions (79 supported roles, 59 held alternatives). English roles distinguish a formally attested process, an associated object or participant, historic form versus recent specialist usage, and different senses that happen to share a spelling. German exact original articles and source-corroborated present readings are recorded separately. No inferred shared F, stable lexical identity, family admission or rank direction. Both pairs reproduce byte for byte and all original-state/regression checks passed.

For reproduction stage `national/v56-proof` and individual original evidence captures, use the already-published `apply_national_recovered_exact_cohorts.py`, exact previous V55 databases and paired V55 export, and reviewed manifest SHA-256 `cf49c634549d181355a8461850a291cbc37306ae1bb34338474897d670676730`. Scope is EN/DE/RU national work; no production or final acceptance.

## V57: exact classical, form/flux, geographical and German roles

The V56 pair gains 140 exact positions, 72 documentary and 68 retained alternatives. The classical evidence includes exact scoped Latin source ranges alongside independent archaeological, geographic, and published domain English uses. English lexical senses and German documentary roles remain tied to individual model/reference/lane; orthographic or historical proximity does not extend them. No rank, frequency, membership or baseline changed.

Replay with `apply_national_recovered_exact_cohorts.py`, exact V56 inputs and handoffs, and V57 manifest SHA-256 `e651677d72787303ecefc1eeb16487a686d7d63f384af37abe4000a3ae9bc674`. Original evidence locators and their byte checksums are listed separately. Both projections reproduced and original-table and six-language guard checks passed. Not final acceptance.

## V58: exact `fluxus` versus `fluctus` comparison

The complete pinned English word/POS inventory, primary usage, lexical donor statements, and exact prior pool rows independently support removing three typed nouns from the **FLU / English / Latin fluctus** comparison only: fluxbrane, fluxonium, and fluxtube. The attested technical donor is English flux (via fluxon for fluxonium), from Latin fluxus, not fluctus. Five unresolved comparisons in each projection still overlap; no newly certified representative. Chemiflux, existing membership, frequency, and unrelated reading/model data are unchanged.

Replay `apply_v58_exact_fluxus_rank_guard.py` from the exact V57 pair and original pinned EN lexicon and archive with V58 proof SHA-256 `7204c3e9f1e1d62d17444a8d4bc5ae7c6ef769dd4bd6e74ddf2582094324b235`. The two independent outputs per projection were byte-identical. Independent all-table audit checked exact rank-only deltas and the general six-language guards.

## V59: national moderation, writing, reaction, and model cohorts

The V58 national pair gains 289 exact lane/model/reading positions: 131 source-backed roles, and 158 alternative or held readings. Distinguishes English actual sources for moderation, signatures, transcription, technical and institutional uses, and German exact chemical reactions, model forms and readings of Natur. The conditional rank evidence for unsubscription is attached to its real narrower immutable typed comparison; no source frequency was changed. No form identity, automatic membership, global rank, or threshold inference.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V58 pair, paired V57 exports (coordinate witnesses), and V59 manifest SHA-256 `4b4f0d08641abdd7aab1c2936cb31f68e05f8c6a0495e58f04df37cab3eafff8`. The two independent outputs per projection matched byte for byte; the all-table and six-language validation reports are included.

## V60: retire two exact Sonderkurs historical comparison rows

The recorded CURR German ex-/excursio model had two ancient null-reference comparison envelopes. The original immutable candidate queue and each stored frontier row resolve both envelopes only to Sonderkurs, including the two original source ordinals. The complete pinned original article identifies its only reading and documents Sonder- + Kurs; Duden explicitly traces Kurs to cursus, not excursio. The existing active cursus-model binding to that original head, POS and reading matches and is unchanged. No general bare-reference-to-POS assignment is made.

Exkursion is now strict within the documented and recorded comparison pool in both projections; global candidate coverage is still not established. No membership, IPM, F interval, other rank, production or complete-stage declaration. Both replays matched and the independent all-table and six-language guard audits passed.

## V61: written marks and national SOL–VOC exact evidence

The V60 pair gains 200 exact lane/model/reading positions: 85 documentary roles and 115 alternate or unresolved readings. German Schrift-type roles have two independently validated projection paths; English distinctions include soliloquy spoken on stage, field-specific usages of solution, and movement/action roles of the lexical term. Older captured source bytes are checked separately from the independently typed live rank records. No broader membership or frequency conclusion has been inferred.

The streaming GCIDE reader is byte-equivalent to the prior random-access reader over all 11 requested test members. The retrieval substep measured 2.027 s versus 0.638 s (3.18x in that run), not a whole-project speedup. Whole-pinned-lexicon diagnostics found no pure inflection-only examples among 2,897 consequential typed English targets in the checked cohort; four exact spelling-only variant heads were documented without merging lexical senses or transferring F.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V60 pair and corresponding source pin V61 SHA-256 `fd9929f043fb44a8e82bc50b774a8526fc31df575d994e1e194c304e7d7f1ebc`. Coordinates in the prior V59 handoff are pinned individually. Both outputs matched and passed all-table and six-language guard audits.

## V62: exact existing German successors and recorded representative updates

Seven German model scopes in each projection had old anonymous envelopes whose original validated origins point only to three words. The independently verified live active scope for each word belongs to a different documented model: Effektivstand via effektiv (FAC ex-/effectivus), Direktträger via direkt/directus (REG di-), and Höllenspektakel via Spektakel/spectare (SPEC specto). The prior frontier rows are not assigned POS or senses by spelling; only their exact old model comparison is retired after current source corroboration.

Both projections retire 13 prior comparison positions (recorded-pool evidence duplicated across the two rank tables is not double counted). Five additional representatives are strict in the main recorded pool and six in the conditional pool. Conditional factor differs from main factor; both projections retain the remaining competitors and no global certification is inferred. Interim remains as a documented hold because the active counterpart gate was not satisfied. No memberships or frequency intervals changed.

Replay `apply_v62_certify_exact_de_successor_rank.py` from V61 with the pinned exact guard proof and source files identified by hash in each guard. Each projection reproduced twice; all-table, six-language and targeted audits passed. Production and methodology were not modified.

## V63: specialist family contrasts and previously missing German exact sources

The V62 pair gains 162 exact lane/model/reading positions: 66 source-backed documentary roles and 96 alternate or held readings. Adds exact English source body and changed lexical scope checks for FAC/VEN/PAT and NUMER/PED/VOLU/PUR, plus twelve live German roles supported by independent sources (eight distinct headwords). The signed scan of the frozen German dictionary records edition-specific absence, not global exclusion. One published German source is a scan, whose rendered page and OCR bytes are independently pinned. Technical and historic references are retained with each relevant exact reading.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V62 pair with V61 staged export coordinates and V63 manifest SHA-256 `4cc12337eae77816e89fae59fb61f9d018e011044479bdbbedac7f3cf5a1bc36`. Repeated pair, all-table and six-language checks passed. No frequencies, ranks, protected memberships or normative production changed. Includes the independent raw-origin and rank verification for V62, which recomputes 5/6 newly strict representatives within their recorded pools only.

## V64: Interim as an exclusive negative for one legacy rank model

The original German frozen head's two modern readings and FWB's additional confirmed historical reading all originate from Latin interim, not intervallum. The exact old original model payload and unchanged prior candidate queue identify both null-reference positions as exclusively Interim, including original ordinals 0 and 1. No archived or active lexical/member scope was found; therefore the negative applies only to the comparative envelope, not to admission, identity, or POS assignment.

Two exact older comparisons per projection were retired. The independently separate typed interval adjective remains unresolved and could still beat the incumbent. No new representative, frequency point, member, or global coverage claim. Rebuild, all-table and six-language checks passed. The bulk diagnostic for old envelopes with a different live positive model was then applied and returned zero additional actionable candidates on the V62 checkpoint, without modifying it.

## V65: national scope of seven English families and four German heads

The V64 pair gains 113 exact model/lane/reading records: 47 source-backed roles, 66 alternate, uncertain or narrow formative-contrast positions. English exact scopes include dentin resemblance vs material, surface indentation vs an edge notch, concrete textile technology vs a textual use, judicial handover vs rescue and delivery. German documented roles include institutional terminology, market correction/manipulation, project disruption and the physical reading of valence band, each restricted to its model and declared typed evidence. The three formative contrast positions remain scoped evidence only. No F, IPM, rank, membership or normative changes.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V64 pair and V65 manifest SHA-256 `83a1e12b920724d72e27bc1e0344f685661b56d41a63dcfc56fdd3e8a6877d93`. The two independent replays matched and passed all-table, six-language and targeted tests. References in the separate German source gap audit are not exclusions.

## V66: exact typed clipping and reversed-prefix rank comparisons

Both independently frozen noun and verb readings of convo are shortened from conversation, not intact VERT-family evidence for the con- model. Retroject is formed with retro- and -(pro)ject, corroborated by the published entry and an independent linguistic treatment; its exact typed comparison is invalid for the intact pro- model. The remainder of the JAC family and any differently scoped rank comparisons are unaffected.

The full original 534 MB English source found precisely the two exact convo POS records and one retroject POS record, one sense each. The immutable record and current typed comparison coordinates were validated in each projection. This removes three exact typed comparison rows per projection in the two models only. Neither model had a documented incumbent, so existing flagged overlap rows remain scoped, and no new representative can be certified. Input membership, frequency, protected exclusions, and all other model data are unchanged.

## V67: interval adjective, contact chemistry terminology, and another seven English families

The V66 pair gains 79 exact positions: 32 documentary roles and 47 held or alternate readings. German intervallisch is independently attested in the musical pitch-interval reading, narrowing the earlier structural-only hold without deleting it. An exact exclusive borrowing direction remains unproven, the adjective does not yet have an exact approved F receipt, and it can still affect the Intervall representative. Chemical Kontaktverfahren is documented in its own exact reading, not merged with social or other specialist uses. The English cases preserve protected lexemes and narrowed lexical role boundaries.

The separate NASC diagnosis physically verified all compatible origins of five anonymous comparison rows per projection. Neither a historically attested serf sense of neif/nief nor an existing protected exact naive decision may be dropped or expanded by a same-spelling inference. All five anonymous rows remain open under the current evidence and ranking.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V66 pair and pinned V67 manifest SHA-256 `0c15ed27f0ed61cba986d2b1a2508eaad8d2cf4f78629183ec05e25b103c5fda`. The two independent repeated builds had identical hashes; all-table, six-language and targeted checks passed. No frequencies, memberships, ranks, or production changed.

## V68: exact Russian projection handoff and lexical-lineage hold

Two previously validated source readings of манёвренный were missing from the conditional documentary handoff despite a matching exact pre-existing typed comparison. This stage replays both immutable physical slots from the original Russian dictionary, verifies the same active манёвр anchor by exact member and sense, and attaches only the two documentary source readings to the independently verified conditional role. Main's existing two proof links and both projections' frequency bounds are unchanged, including the separately excluded military sense of манёвр.

For мебель the precise frozen furniture noun and published Vasmer / Saxon Academy lineage support a historical link to Latin mōbilis via meuble, not identity with the physically movable adjective. Form correspondence, admission and exact comparative selection remain open. No raw candidate frequency was filled or re-estimated.

Replay `apply_v68_exact_ru_source_handoff.py` from the exact V67 pair and the original pinned Russian gzip. The all-table audit proves one new lineage note in the main projection and three notes in conditional (same lineage plus two transferred exact source readings). Both full replays reproduced, and six-language and targeted checks passed.

## V69: documented family source roles and old anonymous origin packets

The V68 pair gains 160 exact lane/model/reading positions: 62 documentary roles and 98 alternate or held positions. The English distinctions include source-specific root-relative events, among them cursive manuscript or type, original claims and recapture, creative vs creature, geometric tangency and acoustic vs electric use. German exact models verify seven written form or historic paths with previously edited source provenance. The two independent replays matched; original-table, six-language and targeted checks passed.

Two separate applied, nonmutating diagnostics distinguish the older problem from current typed research. Exact legacy pool origins resolve to a single literal for 52 anonymous positions per projection (26 EN, 23 DE, 3 RU); other groups may have several viable origins. Existing physical-source recovery gives first-location context for 276 of 446 bare English spelling targets and 103 of 114 German targets. These counts do not assign a part of speech, establish lexical identity, or make a valid exclusion.

Reproduce the exact annotation cycle with `apply_national_recovered_exact_cohorts.py`, V68 inputs, and V69 manifest SHA-256 `3f3a69cea74b78f6f4758a6630f9395465bdd71dfe0a3d4830321ac6a77d5cdb`. No frequencies, ranks, protected memberships, underlying production or completeness assumptions were changed.

## V70: one-pass physical recovery and independent legacy envelopes

The physically missing spelling lookups in the currently recovered bare-origin cache were checked in one forward scan per original dictionary, without editing SQLite. All 170 English spellings were located (211 original dictionary records). German found three exact spellings and six case-only articles, keeping those six separate; two spellings are still unlocated in that edition, not excluded. Both full extraction passes produced identical source bytes and receipts. Joining only to independently typed current comparisons located 40 English typed research positions not yet documented and recognized 82 existing EN/DE proof positions without reopening them.

Three independent reviewed cohorts cover 52 English positions (26 uniquely named original envelopes in each lane), 13 overlapping German positions, and six Russian positions (three named origins in each lane). No anonymous or bare origin is treated as a typed lexical identity. Existing owner exclusions, including the specific English accrue and German naiv records, were preserved without extending them to other readings. Unresolved old candidate origins are retained as exact alternatives where the physical source still allows them. No rank, admission, or frequency changes were made. The V69 pair remains the latest SQLite checkpoint.

Reproduce with `restore_nonoverlapping_bare_literal_loci.py` from the exact V69 bare-literal coverage input and pinned complete originals; `prioritize_newly_recovered_independent_typed_loci.py` uses current typed V69 handoffs. Three new origin-envelope regression tests cover equality, missing underlying origins and ambiguous repeated numerical historical envelopes.

## V71: recovered English source roles and separate live binding acceptance audit

The V69 checkpoint (unchanged by documentary recovery V70) gains 57 exact source roles from the independently typed English handoff: 27 documented roles, 30 holds including three exact Germanic fist readings of nief across both projections. The eligible historical serf reading remains separate. Current typed rank stream digests, frozen source slot bytes, and exact admitted archival anchors are all checked. This does not assign a part of speech to a bare legacy name or expand an exclusion. The supplementary German source audit marks possible readings/uncertainty without adding them to the live comparator ledger.

A separate live acceptance audit found 3,713 already admitted model-bound scopes per projection (1,509 EN, 1,358 DE, 846 RU). The only retained member-table row without a binding is an explicit protected archival exclusion, not an active admitted scope. The audit separately records 36 original residual scopes and 23 archival groups (12 bound, five historically alternative holds, six open only as held or mismatched archives). This verifies live member binding coverage, not external competitor completion, frequency completion, or global acceptance.

Replay `apply_v71_independently_typed_frozen_source_roles.py` from the exact V69 inputs and original signed V70 source archive. Both replays matched and passed all-table, six-language and targeted checks. No change to membership, ranking, frequency or production.

## V72: original literary, specialist and physical source roles

The V71 pair gains 115 exact positions: 35 documented roles (31 English, four German) and 80 held readings. Original English sources clarify aperturate pollen, nonparametric terminologies, exact memorialize senses, temporal readings, and the ferruginous naming scope. German exact typed references and archived reading bytes independently corroborate Siegerjustiz and Signalprotein only in their documented lexical senses. Separate German sources with donor or gloss mismatch remain held, not excluded.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V71 pair, pinned former V69 handoffs and V72 manifest SHA-256 `7b737574de865404fdc62a93681b205e9c228d1c3712e1fc7132d8b6f9b4e38d`. The two independent data rebuilds matched and passed all-table, six-language and targeted checks. No change to member, frequency or rank data.

## V73: exact small typed family scopes after prior-review deduplication

The V72 pair gains 42 exact positions: 17 documented roles and 25 held/alternate positions. Ten already-reviewed positions were excluded by the current exact model/ref/reading keys and each existing proof hash. New source roles include separate printed inexistence readings, nonfluent speech and internatal as a birth interval; the distinct intergluteal source does not make the entire head a wrong comparison. The surviving renegader source is specific to desertion or changed allegiance and not an inference about every historical outlaw. Neither the typed identities nor the held readings alter rank, frequency, admission or the active method.

Replay `apply_national_recovered_exact_cohorts.py` from the exact V72 pair under manifest SHA-256 `91f2ec56e5323030d7768d58cb4569b417d9dd07d4aff44fdf2da85ac45d2f32`. The two independent data rebuilds matched and passed all-table, six-language and targeted checks. The NED OCR excerpt is matched to its actual printed morphology line rather than a paraphrase.

## V74: original dictionary recovery and exact typed documentary roles

The V73 pair gained 45 exact lane/model/reading positions: 24 supported documentary roles (including one German conditional historical source role) and 21 precisely held alternatives. The English anatomical premental/postmental readings remain separate from any psychological uses of the same words; no entire comparator was retired. The German evidence distinguishes military-readiness from figurative mobilmachen without changing membership, frequency or rank. Earlier confirmed or excluded memberships, all existing tables, all six original language guard scopes and production are unchanged.

Replay with apply_v74_exact_full_original_source_roles.py, the exact V73 pair, the original project archives, and the portable JSONL in v74 staged under national/v74-proof/. The original selected articles are referenced by URL and SHA; mutable copies must not be substituted as exact archived bytes. All-table audits, semantic guard checks, two byte-identical builds per projection and exact worklist receipts are included. After this checkpoint the automated first-locus queue lists 483 English and 146 German literals; these are neither new memberships nor final unresolved comparisons. No national or global acceptance claim.

## V75: original authorial readings, plus negative frequency-reuse audit

The exact V74 pair has three independently scoped original-author readings in each projection: psychological premental and postmental (not the same words' anatomical readings), and German economic Sektorwandel. Adjacent words or homonyms do not inherit their scopes. The existing active model anchors, exact comparator rows, admission, IPM, rank and all original tables are preserved. Separately, an audit reused approved bounds for 358 primary-rank comparisons across English, German and Russian; no additional strict inequality was supported. The retained unknown or ambiguous quantities are not zero.

Replay with apply_v75_independent_authorial_readings.py, exact V74 SQLite and V74 exports, original ET11, the two cited proof JSONL, and pinned original language sources at the names shown in original-source-sha256.txt. This independently checks the exact original wording with page/line/blob hashes, existing live anchors, immutable candidate rows and unchanged source-coordinate boundaries. A mutable source whose bytes differ must not be used as if it were the pinned original. Two reproduced SQLite files, all-table check, and six-language regressions are attested in v75. No normative or production changes and no completion claim.

## V76: exact English VAC rank-only correction, and German singleton handoff

The pinned lexical inventory contains exactly one English bakwit noun reading. Its documented reborrowing materially changes the ex-/VAC form. Only the matching typed candidate in the less projection was taken out of the recorded VAC ex comparison (the same row in two mirrored rank views, not two cases). Its three other contenders and incumbent are unchanged. The conditional counterpart was already strictly below the incumbent; that entire database is unchanged. No word, membership, binding, IPM, corpus evidence, protection, normative or validation data was removed. Original source case scope and the exact older donor anchor are independently checked in the replay. The Kapampangan example corroborates adaptation, but does not replace the exact Cebuano lexical bridge. No new representative is certified by this change.

The appended German audit separates 134 model/lane positions with a single influential remaining comparator, 48 of which have a positive incumbent floor and a documentary locus and could benefit from a stricter typed bound. The older approved F intervals did not settle additional winners in this audit. These are handoff positions, not 134 words or 48 certified outcomes.

Replay apply_v76_exact_bakwit_guard.py on the exact less V75 SQLite, original archives and frozen English edition, with v76 proof JSONL, v74-bakwit-rank-audit.json and the three individually hash-pinned originals staged in v76-proof/source/. The V75 compact replay in v75-recovery/ restores both full V75 databases exactly from the V63 pair; order and checked hashes are in its README. Latest V76 local reproducibility and scope audit receipts are in v76/. No national/global acceptance or production deployment.

## V77: animal-like and salt cellar, plus retained internal frequency overlaps

National evidence tables record one ANIM source reading and two SAL source readings per projection. Animal-like retains early animālis from its creature noun, but the live spiritual adjective is not that reading. The narrower old salt-vessel reading follows saler, salier and salarius; the modern orthographic reshaping and separate shaker reading are left unresolved for admission. No entire word, model, rank, frequency, membership or protected decision is inferred. The separate German audit documents 11 reused precise comparisons, none safe to retire.

A mechanical, separately reproducible census of the current recorded pool distinguishes 738 strict representative choices and 184 models whose remaining issue in that pool is solely overlapping admitted frequency intervals (less); 848 and 175 respectively in cond. 773/672 models still have at least one potentially relevant external or legacy comparison; do not combine projections or confuse these models with distinct literal lookups or a globally complete candidate population. No model is marked objectively historically impossible by this census. The exact per-language machine-readable record and input/output checksums are in v77.

Replay apply_v77_exact_animal_and_salt_source_roles.py with the V76 pair, V75 and V76 exact comparison exports, the immutable English edition, and v77 proof JSONL under national/v77-proof. Stage the two open source captures using their exact primary source checksums. The V76 conditional SQLite equals V75 by design. Targeted tests, two byte-identical builds per projection, and all-table and six-language guard results are included. No production change or task acceptance.

## V78: later anatomical forms do not rank in the numbered time branch

The existing English TEMPOR temporalis model is anchored explicitly to Latin n47728 sense I, time, not the temple. Two typed adjective comparisons (basotemporal and frontotemporal) have exclusively anatomical readings in the frozen full English inventory and so are removed from that model's rank pool only in each projection. The printed dictionary distinguishes the two temporalis formations, and the original numbered time model and two active archive anchors are unchanged. This does not decide the disputed deep relation between the two Latin bases. The bare basotemporal row and independently documented time-related abtemporal and mixed extratemporal remain. Both projections go from 13 to 11 existing overlap flags, with the time-model incumbent still unresolved because its admitted intervals overlap. No deletion from the lexical index, new model assignment, F or scope enlargement.

Replay apply_v78_exact_temporal_rank_guard.py with exact V77 SQLite pairs, original ET11, the pinned frozen English corpus and original GCIDE, and v78 proof JSON. The two hashes named by proof_of_exact_old_model_time_constraint refer to earlier repository artifacts in the parent 6.4.3 models directory. Replay also uses the exact existing V36 technical proof; do not broaden to unresolved bare scopes. Both builds and all-table/six-language guards passed. No global or production acceptance.

## V79: reuse four English historical bases over 15 typed comparators

Replayed the original locked exact source rows for 54 readings on fifteen typed comparators, each projected twice (108 exact role positions, not 108 words). English ANIM, SPEC, REG and INTER are separate authorial/lexical branches. A full subreading supports the spiritual animally case in each projection. Seven historical REG readings per projection document the relation but are held because a modern g/roy shape judgment is not established by that relation. The rest preserve exact semantic contrasts, unresolved readings and the two extrapolate formative-replacement readings without taking the entire rank competitor out. All previously admitted word senses and their frequencies, archived protections, rank snapshots and non-target data are unchanged. Any new strict exclusion requires an independent complete typed inventory.

Replay apply_v79_reused_exact_reading_cohorts.py with exact V78 SQLite and frozen-language physical cache, V76/V78 exports, and v79 proof files plus original primary-source captures named by SHA. Both independent replays matched and all prior tables, six-language data and the three targeted checks passed. No normative, production or final acceptance change.

## V80: exact English PED, FAC and smaller roles; German SAL source conflict

Reviewed 26 specifically localized English source readings (49 projection positions): 6 affirmative readings, 15 distinctions and 5 held. English pedale cloth points to Lat. pedalis for the cloth reading only; the separately named Pedalion does not establish a source for the claimed canon-book sense. The old excluded fetish anchor was not reopened; a physical amulet-related source word was not promoted using an unrelated active factitious anchor. FAC ad-/ex- and the other roots preserve separate historical, semantic and morphological scopes.

German six specific typed SAL comparators were checked in both projections (12 documentary positions). The direct salata and longer insalata routes are both retained: the evidence does not establish a uniform early in- component. The newly verified Salatmarinade use names dressing applied to mustard greens; it supplies a vocabulary context for the active leafy sense but cannot eliminate the historical branch uncertainty. The other senses are prepared food or figurative. No prior member, protected scope, rank, frequency or production changed. 61 exact documentary positions were recorded, not 61 words.

Reproduce with apply_v80_exact_linguistic_batch_en_and_de.py on exact V79, the immutable English physical cache, V77/V78/V79 rank exports, V69 native review copy, original ET11, and the original source captures with hashes listed in v80. Both outputs matched byte-for-byte; all pre-existing tables, six-language guard data and targeted tests passed. No acceptance claim.

## V81: whole typed extrapolate comparison and strict-worklist correction

An independently repeated full inventory confirms that both exact English verb readings of extrapolate use the historical wordplay extra- + (inter)polate with replacement of the relevant inter- formative. Only that one typed comparison is retired from the existing English INTER interpolo model in each projection (two rank mirrors per projection). The two other competitors remain, and the same result and incumbent stay unresolved. No deleted lexical, membership, frequency, archive, protected or other model data. Replay the exact V80 database pair, original frozen English corpus/source, ET11 and V81 proof with apply_v81_exact_extrapolate_guard.py. Both reproduced SQLite pairs and all-table/six-language guards passed.

The independent priority audit fixes a conservative export issue: absence of a unique representative does not prevent an admitted witness from ruling out another candidate as the most frequent. Verified strict comparison against an exact admitted model witness moved 568 (less) and 934 (cond) existing comparison rows out of current representative-search priority only. They are still in the exact full-coverage and morphology agenda; no additional representative is picked. Seventeen and nineteen additional potential divergences from the stored overlap flags are withheld for separate review. This is not a reduction in counts of unique words, families, or unresolved source requirements. The machine agenda is provided separately from the evidence-only ranking priority program and required no SQL updates.

The live worklist also distinguishes two archived English lookup targets with no exact current comparator slot; their raw lookup visibility and historical records remain, but they no longer falsely count as unreviewed live typed candidates. Exact worklist inputs, all rank-only scopes and witnesses, checksums, and two byte-identical agenda replays are included. The two worklist unit tests confirm ties and unresolved grouped-envelope alternatives cannot be forced out. No production change or task acceptance claim.

## V82: four exact typed source roles per projection and alias-safe lookup

English WikiProject is evidenced in an early original revision and the editorial guide as a collaborating group, not an ordinary project title. Vacist is exact in an original Ugandan case study with the school-leaver reading; its unchanged VAC form is independent of the bakwit comparison. Both formations and original anchors are documented without equating their distinct exact archived readings. A separately attested capitalization variant remains separate. German Kontaktdruck recovers the exact historical photographic-contact reading and printed authorities, while Präventivschlag recovers the historical prae- before the compound with a current exact noun source. These are dictionary and textual roles only. No ranking, IPM, lexical membership, protected choice or production change.

The worklist now reuses existing proof when the stable model, language, comparator and exact word agree, even if an old family display ID is an owner-family alias. This avoids redoing the three documented Justiz first-locus lookups. Historical rows with no current comparator are still retained as historically separate records. The aliases and separate holds do not become equivalent lexical readings. Two byte-identical builds and prior-table/six-language and targeted checks are included. Replay with exact V81 databases, original sealed English/ET11/GCIDE and prior German source pack, and exact original source captures shown in v82. No final acceptance.

## V83: finish the first-locus phase for currently typed English comparators

Verified twelve exact source positions per projection. The distinct absolute state grammatical and political readings are tied separately to the existing SOLU model; the dishevelled-condition corroboration in the separate ST model does not replace the eight earlier contemporaneous indexed holds. The English quester reading for one who seeks is not a Roman official. The separate original Law Commission use of undevolved fields is physically verified against its exact archived power-transfer anchor; the general frozen dictionary slot remains as held and is not identified with a new source key. The Paleoarchean physical headline distinction (geological versus organism classification) remains an historical record only; the prior typed comparator retirement was already reflected in both current pools.

No new changes to membership, protected decisions, all prior tables, exact rank data, IPM, or production. The live retrieval queue now has no English typed comparator without a first documentary locus (446 English bare literal lookup keys remain; they have unspecified original identity, not blanket lexical acceptance or final historical proof). Reproduce on the exact V82 pair with V81/V82 source exports, the full original English archive and v83 proof/source captures. The author's exact quoted context is pinned by locator and SHA, held alternatives stay recorded. Repeated SQLite pairs and prior-table/six-language and targeted checks are included. National acceptance is not yet demonstrated.

## V84: German specialist formation and exact old English spelling envelopes

German three exact documentary roles per lane attach linguistic faktiv (factum and the earliest derivation), physical Sonolumineszenz (historical luminescence), and causal Kofaktor (not the biochemical or mathematical alternatives) to their documented source contexts. Three other German terms per lane retain exact chemical/electrical/material contexts separately from their different active anchor readings. No rank, admission, F, protected or production changes. The raw original PDF evidence, exact physical layout and cited indexed original text are explicitly distinguished. Replay apply_v84_exact_technical_de_source_roles.py with exact V83 and V82/V83 comparison exports; use the V84 proof and named source byte checksums.

An independent replay traced all 889 consequential external bare English positions in the V82 pair to their historical spelling-only producer (464 less, 425 cond). 501 exact original dictionary loci include an additional 196 transitive coordinates beyond the prior direct cache. These are separate typed source observations, not the identity of the bare comparison. All 889 have a source-locus trail; none warrants assigning an exact POS/sense to the old spelling-only comparison itself. Replay the portable reader with the known exact historical graph/source archives, original English edition and V82 exports; the entire compressed pointer artifact is retained. The independent all-language typed reading diagnostic on V82 distinguishes missing direct exported key from exact coordinates already reviewed elsewhere; 53 less /58 cond German reading links were reused by exact fixture, not re-reviewed.

The separate representative-search schedule on V83 validates 576 less /943 cond exact low-priority rows, including 8/9 more named typed rows from conservative whole-envelope null incumbents where the stored admitted lower guard also proves strict domination. Larger ambiguous or bare envelopes stay held. Neither this priority itinerary nor independent receipts mutate the index or any formula. Tests and reproducibility receipts and six-language guard results included. No national/global completion or production deployment claim.

## V85: exact German morphology positions from original linguistic and scientific texts

Checked six exact native roles per projection. Original verbal irregularisieren and its nominal derivative preserve the documented Latin regularis branch; the plural or participial historical text is evidence for the lexeme and does not become a separate entrant. The exact electrochemical Lokalelement connects to the spatial localis anchor, with the original archived dictionary slot rather than the different premises sense. The reading contrasts for Mikromobil (noun), lower-case mikromobil (adjective), and historical legal Transportierer remain separate holds. No role overwrites a protected record or licenses choosing a representative or estimating frequency.

Replay with apply_v85_exact_de_native_morphology_tail.py on the exact V84 pair, ET11 and V83/V84 exports, original legacy scoped source pack, and exact German original source bytes and page extract pinned in the V85 manifest. Both independent database builds matched and preserved all previous tables and six-language guard scopes. No completion or production deployment claim.

## Exact recovery checkpoint for V85

This previously published unchanged V85 checkpoint is recoverable via v85-recovery from the exact published V52 pair. Its two page-delta restores were verified byte for byte; the recovery receipts are separate from new lexical work.

## V87: remaining live typed first loci and verified second English readings

Fifteen exact evidence records per projection: five independently documented second English readings (single-course load, Czech cooperating micro-region, discourse signal phrase, memorization word-perfect, and life stance), two German exact positive source scopes, and eight German holds. Direktinvestition financial placement is distinct from a general claim of no intermediaries. The original inflected freight usage containerweisen Antransport is not the earlier adverbial usage or the broad frozen adjective. Unconfirmed German comparators keep their exact semantic/role limits, including goods-import Problemimport versus independently attested problem transfer, and reporter at the event versus independently attested gossip reporter. Earlier protected and exact source holds stay intact. The VAC compound capture contains lexical component data only.

The active EN/DE first-documentary-locus queue now contains no typed targets; the remaining 446 EN and 114 DE targets here are original bare spelling envelopes, not resolutions or deletions. Distinct reading review remains open, and no global candidate inventory or final acceptance is inferred. No prior table, rank, member, frequency or production change.

Replay apply_v87_recovered_documentary_roles.py with exact V85 SQLite, both exact V85 comparison exports, ET11, and the published evidence packet staged inside v87-proof/. Use originals for stronger independent replay and verify checksums. The BNetzA original PDF is linked and pinned; the compact exact page extract is independently identifiable (layout page 95), not represented as the full PDF. Small proved V85-relative checkpoint deltas in v87-recovery restore V87 byte-for-byte. Full checks and local audit receipts are included.

## V88: exact REAL, FINE and MOTOR readings

Reconciled 24 documentary positions in each working projection; this is 24 separately scoped readings, not 48 new lexemes. On English REAL, three historical Spanish or Portuguese currency readings are separately linked; two competing historical branches are concretely distinguished and four more readings remain held. Nine English FINE readings are explicitly separated from the already evaluated tenancy reading; ordinary ending, musical marking, legal and other readings are not conflated. German MOTOR provides six exact native documentary scope links including the technical adjective only, without qualifying the movement or musical senses.

The two independent repeats have byte-identical hashes in each projection. The all-table and six-language audits enforce that no older item, membership, frequency or rank was altered. The compact recovery patches apply strictly to the exact V87 inputs, not V85 or V0. Full independent source captures remain pinned by name and SHA in the forensic packet; do not identify a dictionary head as a recorded lexical identity without the exact semantic join.

## V89: original PROCESS, LABOR and TRANSPORT evidence

The 16 exact positions per projection consist of eight English readings and eight German ones. PROCESS has five distinct historical links for the two adjectival and three agent/apparatus/CPU readings; a narrower microprocessor and the two distinct physics terms retain holds. German LABOR and TRANSPORT added eight independent documentary readings. Kindertransport is supported for transport of children generally, not by transfer of the rescue-program reading. The specialized Labormaßstab is localized only through independent Fraunhofer text and is never represented as a native-dump reading.

A separate ledger lists four internal LABOR members with unresolved approved-source bounds in the less projection. The original variation across projections and each original comparison remain unchanged. Two exact byte-identical snapshots, independent retention audit and six-language checks passed. Replay the recovery deltas strictly on V88, not as stand-alone databases.

## V90: automate reuse of exact derivational edges with source-native templates

The structured extractor now recognizes the native Wiktextract `ety :af` template in addition to the older affix forms. A candidate still requires the source's explicit base and suffix, full preserved base spelling, an exact reading and an internal definition link naming that base, a single independent source base reading with exact archived gloss, and an existing active model binding in that projection. Among 3,966 previously unaligned English source positions examined, 1,075 had a single matching structured suffix analysis, 188 also passed the source-linked definition test, 143 retained the exact written base and expected POS, and 15 met the full admission-to-documentary-proof test (5 less; 10 cond). The 126 with ambiguous base sections/slots were not assigned by guesswork. The routine records documentary proof for the precise derived reading only without lexical or frequency promotion.

A further seven exact source reading roles per projection resolve independently verified English clinical, governmental or specialist meanings and keep three distinct meanings unresolved. The 12 less and 17 cond appended roles passed two byte-identical builds, the all-table and six-language audits, and targeted tests. Raw approved corpus lane, ranking and production remain unchanged. The separate LABOR frequency diagnostics replay the existing interval and expose a concrete missing cutoff/provenance; the supplementary original German deWaC is not represented as the approved cleaned frequency input.

## V91: distinguish precise English and German documentary readings

Both working projections append 27 exact roles. ESTATE's nine scope-specific readings share the documented historical status branch. CHARNEL's helm-hinge reading is demonstrably different, while the disputed carnale/carnarium mortuary paths remain open. The calendar marking and predation readings of PREDATE cannot share a donor. The official traffic manual's road-junction INTERSECTIONAL reading is distinct from the original social reading and prevents an unsupported whole-comparator exclusion. German STAAT keeps the sociohistorical court retinue separate from the documented political meanings in Mitgliedstaat and Nationalstaat.

The exact replay, new-only-table guard, and six-language checks do not change any ranking, membership, frequency, protected decision, or independent validation split. The held German first-locus follow-up diagnostic is not an exclusion list. The V91 compact recovery pair applies only to verified V90 bytes.

## V92: exact original printed donor roles from a bulk GCIDE pass

The pinned 0.54 archive was indexed over 131,563 printed head blocks for 3,868 still-unlinked typed English scope positions; 1,790 mapped to a printed same-POS head, and 154 had a unique exact definition at a stable physical source locus. An exact shared definition is retrieval only, and the modern extraction may reuse the same lexicographic text: do not treat these as independent attestations or promote ranks. Ten have an explicit Latin pivot in the retrieved historical etymology. Two ESTATE scope projections were already covered by V91; the eight newly integrated scope projections are archaic altern, the foundation reading of fundament, and two separately pinned remedial/grammatical regimen readings. Their complete printed definition and donor bytes, current physical lexical readings, active archived formative anchors and precise rank comparisons are replay-verified.

Both lanes replay byte-identically, with only the new source proof ledger changed. The 146 other retrieval projections are not ten more changed models; no new membership, rank or IPM is inferred. Recovery deltas apply strictly to the verified V91 pair.

## V93: reuse exact MANU, MOTIVUS and SCHRIFT historical anchors

Both projections add 15 documentary roles. Six MANU derivatives carry the already matched managerial branch; operational megaproject macromanagement and managerly remain held. Separate German originals stabilize four MOTIVUS and three SCHRIFT scopes. German railway and motivational meanings are not conflated, written signature does not automatically inherit SCHRIFT, and no spoken or sense-unlocalized spelling is accepted. Original publisher text captures, where original bytes were unavailable, are explicitly labelled rather than treated as original file hashes.

SQLite content other than the new precise evidence ledger, membership, frequency, representative selection, existing protected decisions and validation partition are unchanged. Independent audit and reproducible recovery on exact V92 passed.

## V94: two exact typed wrong-root comparisons removed solely in Russian FUND

The confirmed active model is the founding branch fundus → fundāre, not the Latin pour/melt branch fundere. Both original Russian dictionary editions and independent Académie/Vasmer evidence confirm that фондю and the embarrassment senses of конфуз belong on the other historical branch. Historical nautical ко́нфуз is a separately documented Dutch-derived homonym, not a counted new member or a basis for a global exclusion.

Removed the two exact outside comparison rows in both mirrors of each working projection, preserving old lookup records, other branches and nouns, and all lexical/model/frequency data. Фундирование is now the sole selected representative inside the documented and currently recorded pool of this one model; its F interval remains [0,100]. Both projections gain one recorded-pool-only leader, no global certification, and no production or membership changes. Replayed exact source, original identities, and both ranking snapshots independently; all-table audit limits mutations to this model's two mirrors and recording of the decision.

## V95: two manually verified safeguards against premature rank exclusion

The exact DONO reading is a shortening of donation, but the verified linguistic evidence does not decide whether the lexicalized noun is independent for within-model candidate selection. Preserve both standing rank records, including the older separate holding evidence. For VERSCHREIBUNG the frozen two typed readings do not cover the current specialist scribal-error use. Grimm, Heidelberg and a recent independent scholarly description preserve that exact comparison; modern excerpt receipts are labelled as normalized source captures, not original file hashes or a verified frequency. No rank, frequency, membership or whole-head suppression was applied.

The only changed table is the new two-coordinate documentary ledger in each lane. Two byte-identical builds and the prior-snapshot page restore are recorded.

## V96: exact English FIN/SUCCESS, German NATURA, Russian CURSUS

Sixteen exact source roles per projection: six English FIN positional readings, five SUCCESS roles, two German NATURA (including the narrow historical school-subject sense only), and three original Russian academic/naval/educational CURSUS support positions. Distinct FIN optics, SUCCESS biological organism, and CURSUS generic/obsolete senses do not inherit coverage from a neighboring vernacular use. The independent typed successful F floor exceeds the upper bounds of the five external success comparisons. This is representative-only search priority, not a rank or inventory deletion; admitted internal candidates can still matter. The Russian original Academy and research evidence remains documentary only and does not manufacture an admitted lexical identity or approved IPM.

Two reproducible SQLite builds in each projection pass independent all-table retention, six-language checks, and targeted tests. Recovery deltas require the exact V95 preimage. Global certification, production, all persisted frequencies and model rankings are unchanged.

## V97: precise TEND, SIGNAL and PON scope reuse

Seventeen documentary positions per working projection. English TEND distinguishes presence, accompanying circumstances, the hospital staffing adjective and the independent hospital role noun. The German SIGNAL branch does not conflate literal routing, biological transduction, and figurative symptoms. Original source examples without a physical dictionary slot are labelled as such. PON preserves the negotiation and logical/assertion senses separately; their typed rank ceilings remain below the approved proposal witness. Proof-only mathematics does not delete comparisons or admit lexical entries. Both exact builds and the prior-data retention audit passed.

A cumulative V85 → V97 recovery snapshot is also pinned in addition to the immediate V96 → V97 page deltas, so restores need not rerun already completed stages. Replay the cumulative recovery only from the verified V85 pair. No admitted frequencies, production, or ranks were changed by V97.

## V98: reuse original PORT/JAC senses and isolate German FORMALIS

Sixteen exact positions in the less projection and seventeen in cond. PORT preserves inward and outward formation branches and separates actions, goods, and general conveyance; the homographic other-source reading and specialized logic remain distinct. An already documented reading was not reapplied. JAC separates the broad general casting-out roles from held legal and other specialized readings; the independently localized non-target technical slot remains outside this batch. Strict witness dominance differs between less and cond, so the two results are not merged. German formell is only a bounded adjective subreading shared with formal, not a transfer to the whole formell head or any spelling-only comparator.

Both exact builds, all-table retention, six-language and targeted checks passed. None of the additions changes a model rank, membership, source frequency, or production setting.

## V99: Russian functional root boundaries and exact frequency follow-up

Three separate штат senses have documented local /st/ → /ʃt/ → /ʂt/ preservation of both ordered support-consonant positions. This gives an exact positive form-and-donor candidate handoff, not automatic external membership admission, approved frequency, or rank mutation. The /j/ reflex for historical g in рояль rules out an unsupported loss-of-consonant argument while the donor/formation and membership gates remain. For мебель the current rank witness previously documented that it cannot beat мобильный, but that says nothing about the unresolved contracted MOBILIS root boundary. It remains in the full research inventory. The private methodology text is not part of this source-intake packet.

Seven separate EN/DE numerical follow-ups are replayed as source limits, not added frequency observations: exact current alternatives, pinned approved list coverage, and the strict IPM upper cap one missing source would need. Unknown evidence remains unknown; nearest spelling or plural rows are not assigned to a candidate. The two exact builds and retention checks confirm no change to admissions, rank mirrors, or input frequency values.

## V100: exact GRAD, HABIT, ACTIV and MANUALIS scoping

Eleven new documentary positions in less and thirteen in cond. Two previously proved GRAD exact readings were detected from the current old ledger and not reprocessed; the independent decline/starch readings are separately preserved. HABIT distinguishes residing from a place or population, and the exact older AHD/GCIDE crosswalk does not assign an active membership to old spelling evidence. German ACT keeps political and generic activation assignments and holds separate. The two newer manualis scopes are musical keyboard and the Russian practitioner nominal; neither inherits the technical noun or the existing adjective frequency, and neither is promoted into the developmental index automatically.

Both exact reproducible builds and independent retention tests passed. No source frequency, model ranking, register membership or production action is introduced.

## V101: exact ALTER/MOBILIS/SIGN and next-step dependency routing

Twelve fresh precise roles in less and nineteen in cond. ALTER separates ordinary alternation, historical proportional reasoning and the choice of another option, and keeps previously linked readings out of the replay. German MOBILIS furniture, the driver word, and the bounded current electric-transport reading remain separate from transferred social or other readings. SIGN separates a Roman officer term, an original civil identifier, design revision and designation; a conservative typed F witness is not a deletion or a lexical assignment.

The new replayable V100 dependency schedule indexes 5,360 language/model/exact-reference/kind groups while retaining separate lane identities and raw rank locators. It pairs the existing frozen dictionary inventory with explicit current proof coordinates, preserves unresolved slots, and routes exact shared full-gloss retrieval back to already published receipts rather than treating it as identity or model membership. Ranked priorities are separate from continued morphology. The Russian STATUS case now has original approved noun-tagged corpus counts, but none licenses a narrower reading-specific bound; its rank is unchanged.

Both V101 exact builds are byte-identical per lane, with the old model rankings and all membership/frequency data unchanged. The V100 registry remains recoverable from the existing checkpoint.

The applied current scheduling receipt independently rejoined 53 less and 58 cond German physical positions to their pre-existing proof records using matching model, exact reference, original edition and line/slot hashes, and the same current proof ledger checksum. These are legacy proof reuse, not new accepted readings or modifications. Relative to the older head-level queue, the bulk coordinate join avoids reviewing already documented positions again while preserving unresolved neighbor meanings.

## V102: precise PED source roles and German stem-vowel distinction

Three newly documented positions in each working projection: the exact longitudinal walking-lane term and the purchasing/logistics position in the English word expediter, separately from previously reviewed homonymous readings, and the German Bindevokal alternating lexical stem-vowel sense. The Bindevokal supplementary specialist sources are indexed original text captures (not original-HTML digests); the editorial root-word source has raw pinned bytes. The two already documented Bindevokal physical slots and the other VOC exact old links are linked for routing without counting another research result. Tested preview: the older 53 less/58 cond physical proof reuses remain; two additional same-sense source cross-references per lane prevent reprocessing of the older two Bindevokal readings.

Both exact byte-identical replays, an independent all-table audit and six-language guard passed. No rank, F, eligibility, or global coverage changed.

## V103: STATUS and English/German LIBER exact role separation; independent open gate

Eleven new precise documentary positions per working projection. English STATUS separates the common geographic boundary, the small sovereign polity and constitutional territorial subdivisions from independently attested physical-state uses and earlier electrical senses. For redeliver, the older legal/answer and mixed release-again readings remain held rather than borrowing the already recorded parcel-redelivery history. German liefern independently supports three narrower senses while preserving the previous form-admissibility hold. Nothing here changes ranks, frequencies, membership or broad documentary scope.

The independent current gate cross-checks both exact SQLite preimages and published-quality handoff streams. All 36 residual and 23 archived scope records are still present with their separately reported dispositions. All 3,713 active EN/DE/RU indexed memberships have their exact same-family/same-language bindings (1,509 EN, 1,358 DE, 846 RU); one separately protected archive-only candidate from the binding-suspension ledger remains archived and is not reopened. The working representative counts 739 less and 849 cond are recorded-pool-only. This is not completion: unresolved typed/legacy identities and source frequency comparisons remain; no global representative certification or acceptance was inferred.

## V104: exact corporate-practices and VERT readings

Four new positions in less and ten in cond. CORP distinguishes adopting institutional business practices from previously established legal entity conversion, and keeps sectoral corporatism apart from the held corporate-influence scope. VERT separates an exact historical connective use, distinct reverse direction, and four previously uncovered conditional noun readings; civil aviation supplies a documentary use, not a local frequency or winner. German maniküren is a same-sense prior-proof crosslink only; its independent original attestation does not imply a new stored reading or proof count.

Two exact builds per lane and independent table retention passed; all rankings, frequencies and membership decisions remain as in V103. Immediate and cumulative V97→V104 exact page recovery are included.

## V105: exact LUMIN and SENT readings

Three distinct English self-luminous readings per projection tie moral renown, prior-to-reflection experience, and self-knowledge to independent exact text and the LUMIN first event. A separate English insentient figurative reading is documented as a hold per projection; it does not duplicate the previously proven literal sensory reading. The context-specific color threshold remains a hold. German LUMIN crosslinks resolve no new positions and do not certify a historical immediate donor. No comparison, frequency, membership, or first-event evidence outside the four exact projected positions changed.

Four new documentary positions per lane, not eight distinct words or ranks. Both replay outputs are byte-identical across two builds; original source hashes and checkable physical pages are described in the proof packets.

## V106: FINE and idiomatic ACTION scope boundaries

Three exact documentary positions per lane. The English verb fine 'impose a penalty' is explicitly denominative from the FINIS penalty noun and not an attestation of the FINIO completion branch. The historical verb 'pay a fine/fee' retains competing routes. Conventional rearguard action is a distinct idiomatic scope, not a basis for a typed frequency or for treating the literal and idiomatic archive scopes as identical. German FORM rank audit is separate: the missing DEU head-by-lexeme upper is not replaced by a single inflected spelling. None of these proofs overwrites prior decisions or changes any ranking.

Both SQLite variants replayed twice, verified all pre-existing tables, and passed independent six-language regression. The attached audit pins that all 3,713 active EN/DE/RU indexed memberships have their exact binding; one archived owner-protected exclusion remains inactive. External-case completion remains open.

## V107: DATE cohort and narrow cross-lane evidence reuse

The English results are 13 distinct calendar DATE readings, one separately evidenced botanical UNDA reading retained outside that historical branch, and one INTER degree-adverb reading distinct from manner. The botanical reading does not remove the typed calendar competitor. The conditional lane additionally receives five already documented German exact physical-scope crosslinks and one independently matched literal-scope crosslink. These six do not count as new lexical discoveries or automatically prove eligibility. Legal Hexenprozess stays distinct from a technical process scope.

15 less / 21 cond exact supplementary positions. No resets, new frequency values, membership decisions or rankings. Both SQLite outputs reproduced twice and all pre-existing tables were retained. German source locations are rejoined to the previous pinned documentary proof hash, not reacquired.

## V108: active anonymous source boundaries and German exact reuse

An original-origin diagnostic scans both live ranking mirrors even when no historical opening survives. Both languages lanes hold 328 live prior-alternative mirror positions each; neither matching frequency nor an old presence certifies identity. The diagnostic was run twice byte-identically, and its source checksums are provided. The English main lane now carries two scoped expone readings (one held irreducible sense ambiguity) and one invocatory reading, attached to exactly two actual active anonymous competitors without giving either a new rank identity or frequency. The exact comparator-snapshot hash and ordinal prevent unrelated anonymous entries from inheriting these annotations.

Eight prior German physical-scope proofs were rejoined in the conditional projection (four concern potentially influential comparisons). Each identical edition, physical line, source-byte hash, independent slot and gloss, active model membership and prior proof history were checked; these are crosslinks, not eight newly documented lexemes. The separately examined German live singleton controls remain held. Both projected SQLite outputs reproduced twice and preserve pre-existing tables, source IPM, protected decisions and rankings.

## V109: shared UNIVERSUS, MANUTENEO and KONTEXT documentary batches

7 less / 18 cond exact scope additions. The prior less universalist noun has an independent corroboration, not another record. English religious, philosophical and ordinary senses remain separately pinned. Later maintainable, maintainability and telemaintenance carry their shared documented historical formative in each exactly tracked family, without collapsing MANU and TEN. Their six exact comparison projections all remain below a separately admitted same-model lower bound where checked; this is priority evidence, not a stored frequency change. German language-class types are distinct from the grammar or rewriting rules used to define them. No rank or membership edits.

Three indexed frozen source caches were built twice byte-identically, covering 8,298 exact original source rows. Their scope and source SHA receipts and rebuilding code are included; the original dictionary contents are not redistributed. The narrower completely automatic suffix audit did not force a new binding when the exact original base could not be matched. This packet passed two full exact builds per lane, retention and six-language regressions.

## V110: exact NASC/natio scopes

Thirteen supported or precisely held positions (one in less, twelve in cond). Ten documentary positives and three separately stated holds. Political status of a proclaimed small entity is not automatically the archive's historical people/community meaning, and the shorter-source linguonationalism scope remains held. Distinct nationality noun and adjective roles are not merged. Family/root evidence points through Latin natio to the established NASC model, not to the unrelated historical damnation-shaped head.

Every reviewed comparison has an exact upper below the separate admitted nationality F lower, proven directly from the locked model, not by sharing that frequency with a new sense. This is representative-search priority evidence only: no admission, old outcome change, new point estimate or global certification. Both latest databases replayed twice and all pre-existing tables plus six language scopes passed guards.

## V111: FACTOR, GRAD, STATE and strictly bounded ANIM scopes

10 less / 23 cond append-only documentary positions. FACTOR exact mathematical and ordinary senses are separated; a broader biochemical gloss is not transferred. GRAD exact positive scopes are separate from four holds; all reviewed GRAD competitor upper bounds remain strictly below the independently admitted typed same-model lower bound. German five Staat compounds were pinned to their exact original head/slot and shared historically documented political constituent. That shared constituent does not flatten national, geographical, economic or legal sense distinctions. In ANIM, keep both documented derivational routes where the older history and later reading are not exclusive. Two already documented exact less ANIM readings are corroborated without duplicate application.

Two byte-identical builds per projection and independent six-language retention passed. All earlier evidence, ranks, actual membership, protected decisions and frequencies unchanged. Exact incremental V110 recovery as well as cumulative V104→V111 recovery are included.

## V112: native Russian scopes from a separate approved physical edition

Two lanes each received three exact documentary positions. The generic immobile or non-developing adjective статический is linked to the documented same Greek statikos route without extending the original mechanics proof or the specialized computing use. Two native манёвренный adjective scopes have exact immediate-parent dictionary evidence, separate from prior mobility readings. They remain held for the exact historic MANU route; no earlier excluded noun is reopened. The distinct native dictionary edition, physical stored lines and original publisher raw checksums were independently replayed. Prior lane-specific mechanics and mobility proofs remain pinned and unchanged.

No new admission, representative, frequency point, or ranking. Both SQLite snapshots reproduce twice and preserve prior tables and six language scopes.

## V113: exact CRED, vocational VOC, FORM, SAL source scopes

14 less and 19 cond new documentary positions; exact existing less conformability is explicitly skipped. CRED belief-worth distinction is not borrowed from gullibility. VOC occupational preparation and historical advocate are bounded lexical scopes, not a religious call or occupational learner; each is strictly below a same-model confirmed interval lower bound. FORM documents conventional compliance, literal/math shaping and held competing uses without merging person, scientific noun or named species. SAL evidence preserves earlier owner decisions and separates frozen sliced-salami metaphor from two original-only leafy-salad uses without inventing their frozen positions.

Repeated identical local lookup of 100 exact English priority heads found the same 130 original dictionary lines and SHA-256 values as a fresh compressed-source scan (approximately 20 s standalone scan against under 0.011 s cache lookup on this machine; this is not total research speed). 4,298 projected pending physical reading links require 2,436 distinct original source retrievals after exact physical grouping; all model/meaning/lane questions are retained separately, and cases without an exact physical slot are not counted as resolved. Two identical grouped worklists were verified.

Both SQLite variants ran twice independently, with all prior SQLite tables, six language scopes, rankings, membership and source IPM unchanged.

## V114: exact INTER/RUP, FAC adverb, CRESC and SCHRIFT batches

3 less / 17 cond independently anchored source positions. INTER/RUP keeps independent family-relative first events and exact person vs ordinary apparatus linguistic scopes; the pun is not transferred. FAC distinguishes calm ordinary uses from separate conciliatory claims or orthographic errors, and keeps special speech contexts distinct. CRESC records exact transitive, incremental and relational senses without transferring old curve or setting-related senses. Less previous concretize evidence stays unchanged rather than being credited twice. German Umschrift has one exact direct first-formative reading and two newly documented lexical scope holds; no conflation of rewritten text and perimeter script.

The independent historical impact sidecar checks only existing exact model IDs and the explicitly retained alternatives for seven protected archival scopes per projection. No selected incumbent is claimed invariant where the current leader or route ID is missing, and counterfactual paths are never silently mapped to active model identities. No new ranks, admissions, protected changes, or frequency values. Repeated exact builds and six-language regressions passed.

## V115: exact CED and FORM/formula native source scopes

10 less / 14 cond documented or precisely held source positions. CED distinguishes agents making concessions from grant holders, and separates the ordinary adjective, the historical parliamentary category, and the grammar term. FORM/formula separates conventional from evaluatively trite; independently published evidence documents the writer of proposals, re-expression, and historically attested adjective. Direct historical noun evidence that was not acquired remains held. The selected FORM comparisons lie below an independently confirmed same-model typed lower bound; no transfer of base frequency to a descendant.

Two actual diagnostic runs, not assumptions: 152 less / 141 cond model contexts have exactly one recorded competitor whose bound matters to the current incumbent; 172 retrieval-routing groups share some tasks across lanes, without promoting any global winner. German case-sensitive original source scans found 129 lookup candidates among 669 exact cache misses; 126 spelling requests overlap 256 live lane cases. Capitalization can recover a dictionary article and its actual original POS, not rename a historical competitor. Each current lower-case row, prior proof, frequency and rank is preserved.

Both output databases replayed twice independently, retained all prior tables and passed six-language checks.

## V116: exact SIGN/FAC, German native and Russian PENSIO documentary work

9 less / 11 cond new exact documentary positions. Independent original scopes support the SIGN/FAC relative first-formative distinction and technical linguistic signifier, with ordinary or specialist alternatives held rather than merged. German MANIP partial exact native readings are kept as holds for active branch identity, not treated as original publisher raw evidence. The German sports compound has an independently exact uppercase typed row; the separate legacy lowercase comparison, source provenance and frequency remain unchanged. Russian PENSIO distinguishes a pension recipient and a historical Academy stipend recipient, holding the colloquial age-only reading. Independent original Russian head, frozen physical scope and printed etymology were verified.

The original-recorded-pool numerically near EN and DE cases were actually rechecked against available approved source evidence. None met a strict, source- and identity-bound frequency upper; no new rank is certified. All prior tables and six language checks passed and both outputs were replayed twice.

## V117: exact archived SEQU form exclusion and recorded-pool outcome

Rejoined the original form-only rejection of pursue under the exact SEQU family boundary. Independently re-scanned the whole approved frozen English dictionary: one literal head, seven distinct original readings, one documented historical root form, no alternate head/POS or spelling case in this recorded source. The stored rank row remains originally bare in the archival evidence. No POS identity was fabricated and the earlier archive exclusion and underlying spelling IPM were not changed. The single exact external row is retired only from this SEQU model's local representative search under both current rank mirrors.

Conditional projection: prosecution (et11:lexeme:10536) at lower F 50.62959370619177 exceeds every surviving current competitor, maximum upper F 33.79590375005123. This is a strict leader in the documented and currently recorded pool, not global completeness. Conservative projection: exactly seven overlapping comparisons remain and there is no new strict representative. Previously excluded similar named records were retrieved for review only; an alternative branch, old spelling equality, or uncertain current identity did not authorize removal.

Both lane outputs independently reproduced twice. An all-table check permitted exactly the three rank projections for this model to change; membership, frequency, protected exclusions, passed language checks, and stored global flags otherwise remain as before.

## V118: exact current accrued and destroyed bare comparison boundaries

In the two locked local ranking models, retire only external bare accrue in CRESC/ad and destroy in STRUCT/de. The approved frozen English source was independently fully scanned (1,499,161 lines); all literal native readings were rechecked at their original coordinates, including the obsolete noun under the same accrue route. None has a recorded admissible form of its respective preserved root. Their old exact formal exclusions stay archived. Matching the earlier frequency number is never used as identity evidence.

Do not retire separate anonymous accrue, typed accretionary, self-destruction, self-destructive, or any unrelated competitor. One or two recorded overlaps remain for accrue depending on lane and two for destroy in both, so there is no new strict representative or global certificate. Independent twice-repeated SQLite outputs prove that three rank projection tables changed only for the two exact local model scopes; all admitted memberships, source IPM, older protection and six-language guard results remain unchanged.

## V119: exact SENT historical nominal, REGUL and German STRUCT scope work

16 less / 17 cond documentary scope projections. SENT keeps excessive emotion, the moral-theory term, transitive versus intransitive later uses, and the original ordinary use separate. REGUL keeps regularis and regulo alongside exact scope boundaries rather than merging their later noun/verb uses. The German structural material result uses two distinct original documents/scopes and one exact native frozen slot; an original-only witness is not rendered as a frozen lexical record. Earlier exact grammatical compounds are not credited twice.

Both lanes independently replayed to identical SQLite hashes twice; no new membership, point frequency, representative or ranking. Original sources, exact document captures, and previous anchored branch decisions keep distinct provenance. All prior tables and six language checks remain unchanged.

## V120: verified Russian component lexical lower bound and existing PON rerank

The original approved subtitle-table numerator uses only the 150 tokens of компонентов and 29 of компонентом with independently proven exact masculine lemma/POS; the prior ambiguous forms are not attributed. The checked lexeme interval is [1.170359, 4.818744] IPM, not a lexical point or a sense-specific count. The formula is re-executed with pinned existing code, without changing source profiles or archive. Frozen spelling evidence is retained as originally written.

The proven F lower changes to 50.58106923326996 with unchanged F upper 56.34108783864459. Component therefore strictly outranks composition within the documented admitted candidates (latter upper 50.19575950559398), in both current rank mirrors and both lane snapshots. The exact unresolved recorded external композитор at upper 55.65300519442191 remains; no strict recorded-pool or global certificate is added. Two releases reproduced byte-for-byte, idempotent on reapply, and independent exhaustive diffs changed only the nine intentionally scoped records per lane, with no membership, source lock, previously protected decision, or unrelated ranking edits.

For replay, set INTERAL_AUTOMATIC_FREQUENCY_DIR to the existing pinned frequency engine directory and INTERAL_PINNED_POS_REPLAY_DIR to the existing pinned POS replay code. Their exact three code hashes are checked at import. The small verified receipt is included separately; original licensed source data are not republished.

### V121: national source readings, no rank promotion
The two replays produced byte-identical SQLite artifacts per lane. Nine exact evidence/hold positions in LESS and ten in COND were stored in the dedicated documentary table. CLAM pro- retains independent recorded senses, not a match to the bare candidate by spelling; no new CLAM re- position. DA information is not calendar data. LABOR distinguishes occupational, political, and group senses and records the first formative where proved. German TRAH records the architectural occupant reading independently of Traktion. Membership, protected exclusions, ranking and IPM were unchanged.

### V122: FACTUM Russian lexical lower bound from exact inflections
Nine original Hermit noun forms, 6,894 tokens, imply lexical IPM [45.075194, 95.622964] after retaining the exact edition denominator and rounding. Bare `факт` excluded from the lower subtotal (noun/particle ambiguity); no sense-point estimate. The pinned project formula raises F to [85.08795205080557, 89.41321000160539]. The one confirmed existing lexical scope outranks documented `фактаж`; external `фактить` and the distinct prior comparison remain open at F upper 100. No membership, protection, method or global status changed. The two replays per lane have identical database hashes. Restore exact bytes using the reversible page-delta package; alternatively, use the audit tool with a pinned prior SQLite, `--base`, `--base-sha`, and `--out` (the two original formula-module directories are specified by the environment names in the replay code).

### V123: scoped English first formative after exact reuse
Applied remoteness (literal distance) and intactness (whole/unimpaired state) in both projections, plus modern gratefulness and inspectable only where fresh in the conditional projection. Independently verified exact frozen source readings, current archived anchors, both existing rank mirrors, printed historical branches and original modern witness locators. No membership, IPM or rank edit. The attached immutable-source form census classified exact inflection slots separately from genuine readings; no whole mixed-reading group was excluded.

### V124: owner-directed Russian PON post-root branch split
The legacy together/con- aggregate was replaced by independently indexed Latin componens (9222 компонент) and compositio (9223 композиция), retaining both original membership/sense identities and all lexical and source IPM/F. Owner clarification: a shared prior prefix is not sufficient to collapse different meaningful root-adjacent formatives; later serial morphology remains inherited. The old model/pool and exact composer archive exclusion remain available in the dedicated split ledger. The unresolved bare композитор comparator is preserved/exported as displaced provenance, not moved by spelling into either daughter model. Both rank mirrors were recomputed but require coverage recheck; no complete rank certification. The six-language regression now accepts the precisely demonstrated one-model net delta rather than a hard-coded historic count. Confirmed reproducibility using independent full table audits and byte-exact page restoration.

### V125: three-language exact post-root formative corrections
Applied 51 source-validated admitted-scope reassignments per projection (25 EN, 15 DE, 11 RU), creating 45 model keys and superseding 6 empty legacy aggregates. The previous prefix model survives only where exact admitted bindings still remain; its original comparator arrays are preserved by ordinal without copying them to children. Superseded models, their exact comparison payloads and keyed routing receipts remain archived and are separately exported for later exact identity routing. Unchanged corpus observations, IPM, F, lexical identity, eligibility and owner protections independently verified over all unaffected tables. Changed partitions automatically recompute their documented candidates and require competitor coverage recheck; no new strict or global certification. Serial descendants reopen only the approved exact parent route. Replayed twice per projection, confirmed all six language regression scopes and compact byte-exact restore. Additional multi-lingual shared-prefix candidates remain under source review.

### V126: 71 additional exact national model binding corrections
Reassigned 38 English, 24 German and 9 Russian exact admitted scopes per projection. Neither meaning nor POS, admission, count, source observation nor frequency interval was edited. Serial forms such as correctionless (correction), multiple German participial -nt branches (later -ia), and Russian adjective inventory lineage remain with the independently established earlier formative event. Added append-only revisions to prevent stale predecessor imports from restoring a shared-prefix-only old aggregate; per-source scope/hash and successive reruns verify stable routing. Preserve ranks involving displaced competitors separately, with certified holdings and objective gaps awaiting exact coverage recheck. Total this clarification: 124 exact reassigned bindings per projection, not counted twice. Full independent table diffs and stable owner lineage against 1783 current canonical EN/DE/RU model ranks; 11 revision tests and the distinct six-language regression passed.

### V127: 67 additional exact post-root scope corrections
Reassigned 27 English, 16 German and 24 Russian admitted scopes per projection. Kept all 191 earlier or current authorized corrections by distinct exact scope in replayable lineage; no raw or prior frequency, sense identity, archival inclusion or owner decision changed. Newly separated historical lexical formations require an independent candidate-coverage check; common prefixes and later sequential derivatives alone do not authorize a split. For example, German *Transporteur* and *Transporter* represent separately documented French agent and English instrument formations; Russian *интенциональный* stays with the documented nominal base *интенция*. Exact legacy competitors from emptied old models are exported as pending scope routing, not silently counted into a child or erased. Two independently audited and restored lane builds, 11 lineage fixture tests, 3 baseline targeted tests and all six language regression scopes.

### V128: national post-root audit and exact separate German candidate routing
Applied a further 73 source-anchored scope moves in each projection (22 EN, 39 DE, 12 RU), now 264 cumulative exact scope changes, not doubled by projections. Genuine later derivation remains grouped; for example *contextualize* preserves the historically first *contextus* branch. Reassigned two independently source-proven German typed PON comparisons: Hauptkomponente to the componens child and Komponistin to the Komponist child. Their old and actual frequency ceilings are preserved; the two original verb competitors remain on the prefix model and keep their blocking status. No new admission, whole-head spelling transfer, complete coverage or strict/global certificate. Independent per-table census found only the exact target partitions and 12 separate PON rank/pool payload changes, all of which reproduced byte-identically on both lanes. 11 revision tests, 3 baseline targeted tests and all six language regression scopes.

Compact V111→V127 cumulative restoration is supplied alongside V128's exact incremental delta. Concatenate each lane's sorted `*.partNN` pieces into `less.delta.gz` / `cond.delta.gz`, check the reassembled compressed hashes, and use the exact pinned V111 database with the existing page restore tool. V127 is then the verified base for V128.
Kompensation remains unchanged pending exact adjudication of whether the earlier frequentative `pensare` is the first significant formative for both historical paths. The selected correction set excludes this one guarded scope.

### V129: 58 additional exact confirmed EN/DE/RU model routes
Reassigned 18 English, 28 German and 12 Russian exact admitted bindings in each projection. Total 322 distinct scope corrections following the root-adjacent formative clarification. Preserved unmodified base branches where no independent root-adjacent formative was established (including Russian координировать and its later native nominalization), and retained material donor ambiguity for координатор. Documentary-only rankings recalculated without assuming competitor coverage; all frequency, sense, admitted membership, protected and unrelated language data retained. Previously verified exact PON comparator routes are unaffected. The append-only lineage proof, independent table comparison and repeatable six-language validation keep old shallow prefix grouping from silently reinstating.

### V130: 41 exact model routes and 55 proof-level comparator joins
Applied 22 new English, 8 German and 11 Russian exact admitted scope changes per projection. The cumulative owner lineage includes 363 distinct scope corrections. Attached 28 LESS and 27 COND precise documentary roles from displaced old comparator rows to their individually proven child model only. Original untyped and protected records, external spelling caps, rank data from before the evidence route, and whole-candidate coverage stayed unchanged. English dissonance/resonance retain their previous assignment until earlier participial scope is reconciled; German Kompensation and kompensieren are demonstrably shared at the earlier frequentative and were not split. The two duplicate full replays reproduced exact SQLite bytes in each lane; the documentary-only step's SQL diff permits only its new sidecar table. Tested correction scope, restoration and the six-language audit.

### V131: 24 exact model corrections, existing child continuation, and 25 DE proof roles
Applied 23 new exact scoped reorganizations (3 EN, 13 DE, 7 RU) and moved the precise acoustic Consonance scope into the already established consonans child; it was not made a duplicate child. English dissonance and dissonant now share their earlier participial model. Resonance is held with two incompatible donor routes; resonate stays in its current prefix model because the grammatical Latin participle does not yet establish a new lexical formative. The DE editorial comparators attach 13 exact LESS and 12 exact COND readings to documented scopes with no migration of their spelling caps, admissions, ranking or full comparator status. No existing protected memberships, source IPM or formula changed. Reviewed same-earlier-formative groups remain grouped. The exact divisions and the evidence-only append were audited separately, double replay reproduced both combined databases and all six language regression scopes.

### V132: 17 exact admitted source routes, without duplicate serial models
Ten English and three Russian sources establish independent first significant branches or exact already validated descendants. Four German exact scopes join already established target models: intentional → intentio, the ordinary breadth meaning of Extensivität → extensivus (the mathematical reading does not move), and emotionsarm / emotionsvoll → emotion. The existing target rank's independent comparator arrays and protected scopes stay intact. Import- without a newly documented root-adjacent formative remains on its original canonical prefix branch; English and Russian incarnation are held, since historical denominal incarnare may already supply the earlier independent formative. Totals after complete exact, repeated replays: 404 distinct owned scope routes, no duplicated projections, no frequency/admission/other-languages changes or new strict and global certificate.

### V133: 18 exact admitted scope corrections and cross-language early lineage
Applied 13 independent scope corrections (5 EN, 4 DE and 4 RU) and 5 exact existing-child continuations: conversation/conversational share the prior lexical frequentative verso, and Evakuation/evakuieren/Evakuierung share the established vacuus formative with Vakuum while preserving distinct lexical meanings. Investor and its two attested descendants form one agent branch, not three. Russian резонанс in its precise physical reading derives through French résonance, while bare резонировать retains the preceding prefix branch and коррекция keeps its uncertain recipient derivation. 422 distinct corrected bindings per projection; unchanged source F, admissions and protected meanings, no prematurely certified child coverage. Required lane-specific exact rank witnesses, immutable historical preimages, full SQL diffs, byte-identical repeat builds, and six-language regressions.

### V134: 11 exact new national formative/serial scope corrections
Applied five English and four Russian exact independent/formative scope changes plus two already-established German natio continuations. The exact NASC scope of international and its documented later Internationalität belong to the same early natio model; homographic INTER-family decisions remain byte-identical. English effect in the admitted action-verb reading follows the independent nominal effectus branch, distinct from efficax and efficiens; Russian effectus vs effectivus separately proved in each admitted reading. Legal контракт and контрактный are held together; do not extend their history to general physical контракция without its exact recipient proof. 433 distinct corrected bindings per projection, no changes to IPM, meaning or admission, and no new strict/global ranking certificate. Both reproducibility replays and separate SQLite/scoped source proof audits passed. Recovery now also streams directly from compressed bases; the generated version-1 delta is byte-identical to the prior uncompressed method on the independently verified lane.

### V135: 15 more exact model changes and two bounded representative advances
Six Russian scope confirmations (including exact physical контракция under contractio, separate from the legal noun and its native adjective under contractus) and nine German serial continuations join or create their proven first-formative model. Total 448 distinct corrections in the owner lineage, not double counted across the two projections. No admission changes or speculative historical changes. Separately applied two previously reconstructed, source-verified frequencies only to their exact admitted lexical scopes: Russian автомобиль takes the strict MOBILIS representative position among recorded contenders (F lower 82.458231; exact мебель ceiling unchanged 64.370777). German INTER Interaktion has lower 4.004110 versus Interaktionismus upper 2.688372, within its currently recorded contenders; separate same-spelling AG membership and its owner-approved metadata untouched. Both preserve open full-inventory and source-sense status; no global or cross-language certification. Each morphology and frequency substep had a full independent table audit, and the final two replays per projection were byte-identical.

### V136: five exact EN model changes and verified scope-only continuities
Independent lexical agents director, inspector, and prosecutor are modeled as their documented recipient agent formations, not as the corresponding action nouns. Exact physical contact and native later derivative contactless share their earlier contactus noun and keep separate readings. The two precise Russian documentary notes separate the frozen procedure reading from Latin processus/processio and the ordinary konkurs reading from concurrentia without touching either bare external/prior competitor array, admission, rank, corpus cap, or semantic coverage. Compiled a no-repeat register for 15 EN + 19 DE proven exact unchanged serial scopes per projection, with current active parent/sense and historical-source guards. It skips only repeat morphology while unchanged; it does not close any whole competitor pool. Total 453 exact approved scope corrections per projection and two repeat builds, byte-identical replay, targeted tests and all six language regression scopes.
