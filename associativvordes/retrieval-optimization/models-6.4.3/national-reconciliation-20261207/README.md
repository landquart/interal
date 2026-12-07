# Stage 6.4.3: EN/DE/RU national morphology checkpoint

Development only; not stage acceptance. Input branch checkpoint:
`d0f591c4af9229902e38e119c0b2849d6386dd5c`. Both projections use their
own input and output checksums. No changes to normative data, memberships,
models, frequency observations, scores or ranked representatives in this
increment.

## Verified changes

- All 36 frozen residual scopes and 23 original archive entries reconciled
  into separate SQLite tables. Fifteen exact owner-resolved scopes already
  had live canonical bindings (EN 12 / DE 2 / RU 1). Twelve archive entries
  are completely covered by those live bindings, six have no active work
  for the preserved hold/exclusion/identity, and five still have genuine
  historical alternatives. No scope was admitted by skipping the hold.
- All existing active memberships, 1510/1358/846, already have a binding.
  Canonical ranked models are 752/543/400. Raw EN model records number 753
  because the pinned ranking already merges the exact Latin uerax/verax alias
  while retaining both original IDs.
- The full national recorded queue contains 4037 distinct relational keys
  in both projections together. Original rows are retained separately, even
  where a diagnostic key has multiple origin/ordinal histories. Across both
  lanes the literal source search sees 3368 EN, 454 DE and 20 RU word/POS
  targets, with unknown POS explicitly flagged. These are lookup targets,
  not certified lexemes, families, candidates or findings.
- All 86 main-lane internal links (19 exact scopes) joined to the current
  research evidence. This includes 10 incidences of exact prior exclusion,
  not a batch re-opening or downstream rank change.
- First external increment retained 160 EN main / 108 conditional exact
  evidence links plus DE 17/6 and RU 3/1 documented formations and RU 2/2
  exact wrong-model links. These certify the cited readings only. They are
  neither authorized admissions nor proof that unresolved homonyms do not
  exist. The four exact FEW historical reviews are separate immutable notes.
- All original tables (51 main, 61 conditional) were independently compared after
  reconciliation, including the partition and all 56,650 source pairs.
  Source observations retain the pinned 23 lists / 8,250,110 rows.
  No corpus scans for IPM were repeated, and no new membership required
  recomputation in this increment.

## Reproduce

Use Python with SQLite 3.46.1 for byte-identical page layout. Work in a
directory with `current/{less,cond}/index.sqlite` and `pos/queue-{less,cond}`
from the predecessor (frontier archive + POS replay kit).
Exact baseline hashes are enforced. Keep archives separate. With this
directory as cwd, store this checkout folder in `national`:

1. Run `python3 national/reconcile_national_formation.py less current/less/index.sqlite national/apply-less.json --apply national/less/index.sqlite`;
   repeat for `cond`. Omit `--apply` for the dry receipt.
2. Run `python3 national/audit_national_formation.py current/less/index.sqlite national/less/index.sqlite national/apply-less.json`;
   repeat for `cond`. Compare the attached audit receipts. The two
   independent reconciliations produced identical SQLite bytes for each lane.
3. Run `python3 national/integrate_national_competitor_evidence.py national/less/index.sqlite less national/first-cycle/reviewed-en.jsonl pos/queue-less/remaining-recorded-competitors.jsonl.gz EN_DUMP receipt-less.json --exclusions OWNER_EXCLUSION_PACKETS --apply national/first-cycle/less/index.sqlite`;
   repeat for `cond`. Supply the pinned EN Wiktextract gzip and both
   historical exclusion packs (`owner-exact-model-decisions*exclusions.jsonl.gz`).
4. Run `python3 national/integrate_national_supplement.py --root . --de-dump DE_DUMP --ru-dump RU_DUMP --packet-dir national/first-cycle --few-pages FEW_IMAGE_DIRECTORY --exclusions OWNER_EXCLUSION_PACKETS --replay --keep OUTPUT_DIR`.
   DE comes from pinned artifact 15495619991. Required FEW page links and
   SHA-256 are in the historical receipt; downloaded scans are not
   included here. Omit `--keep` to validate without saving the derived copies.
5. The census and internal link reports are reproducible with
   `competitor_census.py` and `internal_national_evidence.py`. Run
   `python3 -m unittest discover -s national -p 'test*.py' -v` from the
   baseline root. The production engine was not modified.

The evidence ledger is a checkpoint, not a basis for clearing remaining
competitors or selecting winners wholesale. Another required step is to
distinguish exact admissible lexical identities from unresolved readings
before transferring new cases to frequency/rank. Never use corpus absence
from an incomplete source as a rejection.

## Expanded exact-role replay

The expanded evidence replay supports `--expanded --extra-en FILES --tag
national-v2 --apply-prior-exclusion`. Its source verification checks the
stored Wikt revision bytes, POS/sense identity, explicit constituent text
and (for the new compound packets) the matching structured template.
The native-DE links retain origin ordinals separately; neither a null
historical reference nor a wordform is a licence to prune unrelated
meanings.

The old archive exclusion on EN **scent**, exact scope 822 only, had still
been blocking recorded rankings in nine models. The replay removes that
scope from candidates (main/working × both lanes) but keeps its
memberships, evidence and source observations intact. The conditional
lane gets two leaders, **sentiment** and **sensor**, within the recorded
pool. The main lane gets no new leader. No global proof is claimed.
**tendon** remains on hold: the exact language scope of the earlier
negative decision is not proven. It must not be interpreted as a fresh
rank exclusion. See the independent rank audits and separate receipts.

To produce the expanded snapshot after step 3 above, use the same
supplement command from step 4, with `--expanded --en-dump EN_DUMP
--extra-en national/first-cycle/reviewed-en-compounds.jsonl
national/first-cycle/reviewed-en-transparent.jsonl
national/first-cycle/reviewed-en-relational.jsonl --tag national-v2
--apply-prior-exclusion`. Keep both output lanes independently. The
first-cycle observation and earlier exact replay remain reproducible
without these flags.

Use `frequency_handoff_exact_scope.py` with the five EN proof files.
Its output deliberately retains separate exact source-reading and
spelling IPM records. Across 517 EN main and 349 conditional scoped
observations there was no exact approved lexical frequency identity
that could establish a positive lower bound. No frequencies were
filled with estimates or counted as zero. The unresolved major groups
are external candidate lexical identities and ambiguity between readings
or grammatical roles; natural-language source evidence is necessary
before the next admissibility and frequency transfer.

## Exact archived owner exclusion (EN *fetish*, scope 1127)

A narrower owner-scope audit found the historical explicitly rejected
`fet-` correspondence still active under `fac` / `facticius`. The
authoritative original decision E:2405:83044 cites the exact same pinned
original dictionary line and amulet/talisman reading as the working
archived scope. No later exact positive owner decision was found. This
is not a new linguistic or normative decision.

The explicit replay moves only the experimental binding to the existing
suspension table, saves original model/rank payloads for rollback, and
adds an exact protected guard. Membership, lexeme, sense, original
source evidence and all IPM values are retained. The next documented
comparison is *factitious*, but six recorded upper bounds still reach
its frequency, so the model has no selected strict representative.
Other readings, descendant forms and languages were not blanketed by
the exclusion. Separate preservation audits and repeated SQLite builds
are in `owner-recheck`.

Use the expanded supplement command with `--tag national-v3
--owner-binding-audit national/first-cycle/fetish-exact-owner-correspondence-audit.json
--owner-audit-sha 7df401ae502a1b033bade3b3b6b8cfff6687d354d18ff46a878ca3c1ab3f6df4`
in addition to `--apply-prior-exclusion`. Without these flags the earlier
reports remain reproducible. Source article, authority and supersession
guards reject deviations.

## Pinned cache and extended national replay

No repeated full-corpus dictionary scan is required for subsequent scoped
candidate reviews. The cache locks the original dump hash, physical row
number and exact raw row SHA. The approved private source cache is
`Interal_643_pinned_national_source_cache_20261207.tar.zst`, SHA-256
`abedc33b0e29c679f9c341afc561419d3ff7358066803482a2e8867b48c060e5`.
Unpack it, verify the three cache manifests against the copies in this
folder, then add `--cache-directory CACHE --cache-sha EN_SHA DE_SHA RU_SHA`
to the expanded command. A new locked line outside the cache requires the
actual dump scan rather than inferred evidence. The archives retain
Wiktionary contributor and Wiktextract snapshot provenance.

The v4 invocation adds `reviewed-en-literal-extra.jsonl` and
`reviewed-en-operators-extra.jsonl` to `--extra-en`, adds
`--extra-native national/first-cycle/reviewed-de-second-normalized.jsonl`,
and uses `--tag national-v4` (keep both scoped exclusion arguments). The
English verification of 539 document-linked proof records took about
1.7 seconds through the locked cache on the local run; this is a source
validation time, not total stage throughput. The separately rerun
v4 snapshot reproduced exactly in both lanes. It carries 607 exact
same-formation links in the main lane (539 EN, 65 DE, 3 RU), and 403 in
the conditional lane (364 EN, 38 DE, 1 RU). Counts of links must not be
treated as counts of globally admitted or fully resolved lexemes. The
frequency handoff continues to show no new exact matches to approved
lexical frequency identities. All existing IPM is unchanged.

## Exact disproved archival comparisons

The pinned ET11 package `Interal_etalon_stage_1_1.zip` (SHA-256
`1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72`)
provided exact archived noun senses. The verbatim archive rows, dictionary
entry locations and checksums, and both-lane comparison keys are tied
together in the proof packets. Seven main and six conditional wrong
edges were removed for *hacienda* and *festschrift*. A further four
edges per lane were removed for *negator* and *сонар*. Nothing was
removed by mere spelling, from the archived lexemes, or from national
source frequency observations. The live *scriptura* alternative was
not cleared as part of the *festschrift* case.

For v6 keep the v4 invocation and pass `--tag national-v6
--archive-proof national/first-cycle/priority-exact-archive-model-proofs-expanded.json
--archive-proof-sha e6ace101c9240aefb7beb9e2cf74d96cfb8887dd0f91008a33c73be0cf94eadb
--et11-archive PATH_TO_ET11_ZIP --archive-source-html HTML_DIRECTORY`.
The original source HTML bytes are preserved in the private evidence
archive `Interal_643_exact_archival_model_sources_20261207.zip`,
SHA-256 `f4d13da6831b2f88ff487508c21895598fec5d94e82220aad949ef51413bec2b`.
This updates only 11/10 rank-model comparisons, each replayed in main
and working tables; both SQLite builds were independently reproduced.
Three main and four conditional models gained a strict leader within
the recorded candidates in this increment, not a global representative.

## Exact slots in polysemous source entries

The v7 extension admits documentary proof records, not candidate
membership. The proof now permits an explicit nonnegative source sense
slot only when the exact sense ID is unique in the pinned article and
its gloss still matches. Other senses are never cleared. This gives 12
main and 11 conditional extra model/sense links, including separate
noun/adjective *verdictive* records for *dic* and *ver*, and literal
*intersectional* (inter- + sectional) without transferring the social
sense. Both output databases were replayed byte-for-byte; all previous
ranks, exclusions and frequencies are preserved.

Rehydrate v6, then rerun the integrate_national_competitor_evidence.py
CLI with --append --pinned-english-cache CACHE/en-physical-rows.jsonl.gz
--cache-sha c01bad09b1abb91fcaf065cef9355fdc0d3187fa9471cbac8e23cf55a289d0ac;
supply v6 as the input database, the corresponding pinned original
queue and first-cycle/reviewed-en-exact-sense-multi.jsonl, and write to
a distinct destination with --apply. Output checksums are in v7/.

The native priority dossier gives 26 scoped DE/RU evidence notes. Some
are exact attestations without historical direction; for others recent
archive ordinal rows lack sense identity. No German null-scope legacy
candidate was cleared purely by spelling. The separate verifier pins
all available raw native rows and the exact projected references.

## V8: further model-specific archival corrections

Four exact archival readings were matched to the pinned ET11 rows with
their original source checksums: *pantry*, *indict*, *sonar* and *nonsense*.
Only disproved model competitors were removed: 14 exact comparisons
per projection, in both the main and working rank tables. Live
alternatives were retained (including *panarium* or *dicto* where
appropriate). No lexical identity, protected decision, original F, or
normative index changed. Six main and seven conditional models gained
a strict leader over the currently recorded pool, not over an
unknown exhaustive inventory. The v8 folder contains exact checksums
and independent unchanged-table audits.

Rehydrate v7 in national/live-v7/{less,cond}/1.sqlite, retain the pinned
original rank snapshots under current/, and run
prune_verified_prior_and_internal_english.py --root WORKROOT --out OUT.
The unchanged AHD and NOAA source bytes are in the private evidence
archive Interal_643_scoped_english_rank_sources_20261207.zip, SHA-256
09d11e8e90146d0cf3e9931919c2b5196709da87fd008a2635c21b8332f0a0e2.
Place the four HTML files in national/priority-dossiers/.
The optional --lane switch permits sequential per-projection second
builds on a constrained disk. The candidate rank-only provenance
record preserves the exact removed association and calculation boundary.

The recovery scan located 30 exact old ET11 scope IDs in a single
pinned archive traversal. It retains all null or alternate-family
original links when they lack exact equivalence. Eight additional
untyped-reference English readings are documented separately and are
not treated as exact identities or ranking removals.

## V9: reuse proved morphology for protected scopes

No protected membership or disposition was changed. Seven already
documented exact scopes supply evidence against 25 mismatched internal
model competitors per lane, all in the development ranking only. This
uses the direct reviewed evidence, not the presence of a default model
or a nearest spelling. The preference-only FIN and valuation routes
and the historic tendon hold were not changed. The captured decision
preserves the full source review and exact removed computed comparison.
Five additional recorded-pool leaders were found independently in each
lane. The original source tables, candidate lexical identities, frequency
bounds and all global-certification flags were retained.

Run prune_internal_reviewed_model_alternatives.py --root WORKROOT
--out OUT --lane less (then cond), with v8 verified copies in
national/live-v8. The package pins the two v8 checksums. The v9/
receipts include exact equivalent reruns and independent scope-only
audits. Model and family acceptance still require the unresolved
candidate and dictionary evidence.

## V10: grouped archival comparison corrections

Eight pinned ET11 senses have 13 explicitly disproved links to candidate
models per projection. Both rank tables are updated, 26 links across
20 rank rows. Where two wrong scopes were attached to the same rank,
the candidate interval comparison was run once after both removals.
This preserves all original lexical evidence, decisions, protected
memberships and frequency observations, and yields five more strict
leaders per projection, only against the recorded competition. Neither
the remaining FIN/VAL routes nor the word senses were excluded. Global
coverage and national phase acceptance remain open.

Rehydrate V9 in national/live-v9/{less,cond}.sqlite and original
projections in current/{less,cond}/index.sqlite. Run
prune_national_v10_wrong_model_links.py --root WORKROOT --out OUT
and audit_v10_scope_only.py separately for both projections. Place the
eight dictionary HTML files from the private source pack
Interal_643_v10_archival_dictionary_sources_20261207.zip in
national/v10-proof. The pack's SHA-256 is
4cb98005be6dc3b18803ba54fe4d60d058e832ce0c419857f1d59e00ce90abef.
It also preserves the original FEW scans. The other three signposted
dictionary loci are cited in the reviewed packet; no unpinned corpus
frequency data are imported. Both independent rebuilds are byte-identical.

## V11: exact English model exclusions without cancelling holds

Seven archived senses rule out 14 exact comparisons per projection across
the two rank tables. Keep the anatomical *tendon* hold, do not transfer the
French exclusion for *transvestite*, and do not clear *sensory* from the
*sensus* alternative. *Nonexistent* supplies evidence against the recorded
*exsistentia* and *co-* comparisons while the original protected
counterfactual and its provenance remain unchanged. No new strict
representative emerged. The independently audited original membership,
frequency and other ranking data are unchanged.

Run prune_national_v11_wrong_model_links.py with V10's SQLite files in
national/live-v10/{less,cond}.sqlite and official source HTML in
national/v11-proof. The private evidence pack
Interal_643_v11_english_dictionary_sources_20261207.zip has SHA-256
962231d084cc3456b3a1b4dcd756ccfddc3cd373a43fbb341ddaf139c5ec58c4.
The archived V10 rank payloads pin the exact recorded row, and both
rebuilds were byte-identical.

## V12: reuse German dictionary loci and quantify protected holds

A shared German source packet linked 11 exact word/POS readings to
currently recorded comparisons in each projection. This is documentary
support, not admission, frequency transfer, or a completeness claim.
Separately, both snapshots preserve all seven exact historical hold
scopes and their correlated alternatives. The F audit conditionally
rules out changing the existing documented representatives via the
preferred valuation and indict assignments; this does not exclude
effects from an alternative new model, other candidates, or the top
five by P. All original rows and scores remained byte-for-byte equal at
the table level. No absent competitor was substituted for a source.

Use V11 SQLite inputs and the same original projected queues. Put the
hash-named files from Interal_643_v12_german_lexical_loci_20261207.zip
(SHA-256 4e8c6d33661acc8b5f74cd3cd2fffa88f504ed14e57d1173a5ef0730c58766c6)
in national/v12-proof. Run attach_v12_documentary_evidence.py with --root,
--out, --lane and audit_v12_documentary_only.py with the V11 and V12
databases. The two independent builds reproduce both exact hashes.

## V13: shared-source English derivation evidence

The locked native snapshot supplies 30 main and nine conditional exact
comparison links (29 main and nine conditional heads). Each independently
replayed row joins the explicit lexical formation template, dictionary
sense, admitted base membership, and exact rank row and ordinal. The work
did not merge other readings of a homograph or change any frequency
observation, binding, admission or ranking. Original spelling-only
evidence and protected holds remain in place.

Reproduce with integrate_national_competitor_evidence.py against the two
V12 snapshots, original queues, reviewed-en-v13-normalized.jsonl,
the two pinned owner exclusion files, and sealed EN cache
c01bad09b1abb91fcaf065cef9355fdc0d3187fa9471cbac8e23cf55a289d0ac.
Use --apply NEW_DB --append and audit_v13_evidence_only.py to compare.
Both receipts match exact independent SQLite replays.

## V14: technical compounds and grammatical word formation

Ten typed documentary links in the main projection and seven in the
conditional projection are tied to pinned native dictionary lines or
primary technical sources, the original competitor key and current rank
payload, and the reviewed formative. The VAC and FLU constituents in
Vakuumfluktuation are separate family proofs, not duplicated membership.
For kursikha (курсиха), the script uses the academic Kurs route via
Vasmer, not the nautical etymological base scope 3317 proposed in the
research packet. The raw reviewed packets preserve research provenance;
only the application receipts determine which claims were accepted.
No wordform, protected hold, existing comparison, membership or frequency
changed. The German adjective evidence does not substitute the source
adjective for the grammatical noun meaning.

Reproduce with attach_v14_native_dictionary_loci.py --root WORKROOT
--out OUT --lane less (then cond) and audit_v14_documentary_only.py.
Keep V13 SQLite, pinned original queues and native caches, pdftotext and
the named proof sources in national/v14-proof. The private evidence
pack Interal_643_v14_native_lexical_loci_20261207.zip has SHA-256
a4816b894c4428ac9a13ec0c816a78eddb239f8fbaee4a9465ccad18ead81ae2.
Its receipts contain independent exact-byte repeats and untouched-table audits.

## V15: pinned frequency source reconciliation and explicit proof holds

The exact integer-rounding controls constrain a single denominator under
the best tested hypotheses for both original WaCky assets: 1,774,340,186
for EN and 1,146,309,487 for DE. Edge stripping still reproduces only
95,821 of 133,124 EN and 176,799 of 208,732 DE approved rows. This is
evidence of an incomplete transformation, not permission to substitute
raw aggregates or treat missed lemmas as zero. See v15/BOUNDARIES.md.
No database or rank mutation resulted from these source diagnostics.

For repeatability run scan_wac_source_match.py and
reconstruct_wac_normalization.py from a directory with the two
SHA-256-pinned .7z releases and point to the approved clean JSON files.
The existing read_public_7z helper comes from the adjacent
models-6.4.3 directory; use it via PYTHONPATH. Put the small diagnostic
word lists from v15 beside the input files.

## V16: apply six exact Russian source upper bounds

The main projection now has two strict representatives against the
currently recorded pool: импорт in the PORT in- model and курьёз in the
CUR curiosus model. The six IPM upper bounds tighten the scores of
импортёр, экспортёр and курьёзный using the original pinned Russian
National Corpus and ruWaC tagged exports. Each exact spelling aggregate
is scanned in the full published export, tied to the exact approved
six-decimal row, and rounded outward for a conservative cap. The
combined RNC A tag is therefore a cap, not an adjective point. No
individual sense frequency or positive point is assigned. Both exact
groups of forms are checked against the pinned ET11 archived noun or
adjective and the existing, unique folded lexical identity.

Экспортёр is now below экспорт; экспортёрский remains a live alternative,
so no winner was selected for that model. The conditional snapshot is
unchanged. Neither these results nor the existing strict recorded-pool
winners certify complete external competition. Existing author decisions,
memberships, production artifacts, policies, and formulas remain unchanged.

From national use the V14 main input, original archive et11.zip,
the approved corpus root, the two checksummed raw exports, the three
exact proof JSONs, and apply_ru_importer_frequency_upper.py. Include
the existing POS replay toolkit in PYTHONPATH for full_scan.recalc.
Independent reproducibility and all-table audits are included in v16.

## V17: scoped actor and volunteer corpus bounds

Both projections now have актёр as the strict recorded-pool leader
in the AG actor model. Preserve ambiguous readings but use a conservative
noun lexical floor of 53.21339586 F from exact pinned originals. The
two documentary challenger intervals end below that floor, and the
single typed киноактёр comparison is bounded below 13.793003 F. The
external word is not admitted or discarded from the index. The same
calculation tightens волонтёр and related comparator intervals, but
does not pick a winner there. No global proof or source point inferred.

Use V16 main and V14 conditional inputs and apply_ru_actor_and_related_source_bounds.py
with the original approved and publisher frequency files, exact proof
packet, and lane-specific original external pool JSONL. Include the
predecessor POS replay module full_scan in PYTHONPATH. Independent
audit_ru_actor_source_bounds.py verifies all unmodified tables and exact
scoped changes. Snapshot outputs reproduced byte for byte.

## V18: apply checked original BNC context floors

Five exact lexical-head floors were increased in each experimental
projection after rechecking 63 distinct original BNC XML documents
with exact sentence, token, tag and SHA-256 linkage. The stronger lower
bound for purgatory excludes purgation from the possible documented
leaders of the main purgo model. Purge and purgatory still overlap.
We did not treat any uncertain document as zero, count an old lower
bound twice, use another release as a substitute, or assign a point
frequency to any word or sense. Neither global coverage nor stage
acceptance is claimed.

Use V17 both outputs with apply_bnc_scoped_five_floors.py, the checked
context packet, approved BNC cleaned JSON, and the original source
directory containing the pinned BNC XML archive, filtered raw frequency
file, legacy document ledger and lookup data. As in earlier replays the
POS toolkit full_scan module is imported through PYTHONPATH. Verify
unchanged tables and rank effects using audit_bnc_five_floor_changes.py.
Both independent SQLite builds match their checksums exactly.

## V19: exact original BNC salvation floor

Forty-six individually anchored noun hits give a deliberately conservative
source lower of 0.480186 IPM for the existing lexical head. The higher F
floor for salvation (2.29052146) strictly outranks salvageable's upper.
Salvation and salvage still remain possible; we do not pick a winner.
The original corpus totals exactly reproduce the approved head total;
names and ambiguous tokens were not counted toward the floor. No point
frequency, protected decision, lexical scope or production data changed.

Use the V18 base, pinned approved BNC and original corpus artifacts with
apply_bnc_salvation_context_floor.py and audit_bnc_salvation_context_floor.py.
The independent SQLite builds match exactly in both projections.

## V20: reporter and manoeuvre corpus constraints

The proved lower for репортёр now excludes репорт from its documented
model competition. Neither unsourced diminutive was excluded or assigned
frequency zero. A conservative aggregate upper for манёвр is not a
lower: the independently excluded military OPER meaning cannot be used to
raise the MANU scope. The one external typed adjective манёвренный is
bounded separately, with no membership admission or removal. Neither
model gets a new strict leader. The approved POS interval for another
lexeme remains unchanged by the adjective comparison.

Reproduce from V19 using apply_ru_reporter_and_maneuver_bounds.py
with the same two originals, approved corpus JSON, external queue base,
and the exact proof packet. Use audit_ru_reporter_and_maneuver_bounds.py
for structural and numerical checks. Independently repeated database and
receipt hashes are identical in both projections.

## V21: indexed national morphology clusters

The two projections carry 116 and 100 additional documentary rows for
112 and 96 word/POS research scopes across EN and DE. These are counts
of evidence, not admissions or completed index membership. Verified
literal EN derivational templates and exact historical donor routes are
separate from observed scoped inflections and alternate spellings.
German proof clusters link precise compound readings to attested base
words and source loci. Culinary SAL compounds share the documented
culinary constituent, but are not assigned an exclusive first prefix:
a description of regional salata using insalata does not prove that the
latter produced the former. Similarly, a cross-language comparison to
modifico does not prove the English back-formation chain of modificate.
Keep exact unresolved cases and spelling variants separate.

Use V20 as previous SQLite snapshot, POS queues, pinned native
dictionary caches, standard owner exclusions and the five scoped input
packets. Put the source documents from private pack
Interal_643_v21_primary_dictionary_loci_20261207.zip (SHA-256
ac3ea71c07de46a420f39db91cdd4fbe4ed20ad58f4af87d14ce96aed8476227)
in national/v21-proof. Run apply_indexed_national_morphology_clusters.py
and audit_indexed_morphology_only.py. Both independent SQLite
outputs reproduced exactly; all original tables remain unchanged.

## V22: exact national donor and compound evidence and scoped handoff

The follow-up captures 33 main and 43 conditional independent scoped
proof rows, including exact historical donor, constituent and current
model links. Four incompatible English readings are recorded separately
and do not clear a homographic comparator. Earlier SAL uncertainty
remains documented with independent historical references. The extra
German frozen physical lines and alternative Lewis & Short TEI loci
recover source proofs without using a loosely similar word.

Both independently replayed snapshots preserve all original tables.
The next-step handoff contains separate lanes and original raw queues
for 1,695 national rank models apiece, their exact recorded comparisons
and interval bounds, proof links, 3,619 live lexeme interval profiles,
the original 36 residual scopes and 23 archived sets. A lookup target
or recorded-pool proof is not a new identity, permission or coverage
claim. Unresolved lexical candidates and frequency source needs remain.

Use checked V21 SQLite inputs, the pinned Lewis & Short TEI source
(933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32),
the original owner exclusions, and the compact evidence and handoff
pack Interal_643_v22_scoped_national_handoff_20261207.zip (SHA-256
2e569f15263ca705dea6ff0c5440d56486f4df83784bc377ca58f87e2f4847b3).
The pack is internal; no source corpus text or repeated SQLite archives
are needed in the repository. Use apply_next_native_exact_formation.py,
audit_next_native_exact_formation.py, national_model_frequency_handoff.py,
and prioritize_integrated_national_queue.py. Do not equate this handoff
with closure of the complete national stage.

## V23: apply shared morphological cohorts and remove exact model contamination

New records: 107 main and 88 conditional proofs of exact native
compound scopes. The independent EN proof requires the identical word,
POS, gloss, source offset and model constituent. An etymon or ety tree
is recognized only when the exact original affix arguments and word
direction agree; the labels are equivalent for this comparison. The
micronation record lacks an accepted literal-template link and remains
open. German unresolved luminescence records are held with their
missing recipient-formation evidence. No word was admitted by these
documentary packets.

Twelve incorrect model comparisons were removed per projection, in
both rank tables. For the three protected questionnaire derivatives
the previously approved questionnaire parent already fixes -tio.
A later English post-, pre- or hetero- does not put those exact
readings in the quaesta, ad-, re- or in- models. Keep their true
quaestio model competition and every original protection in place.
Require leads the corresponding recorded pool in both projections;
acquire and inquiry also lead their corresponding conditional pools.
These are not global certificates. No membership, IPM or protected
decision was changed.

Use V22 SQLite inputs, the original rank queues and reviewed cohort
packets, pinned English/German dictionaries, and the private source pack
Interal_643_v23_exact_primary_cohort_sources_20261207.zip (checksum
32fd7342167db7bf0eebcc470ee0f973725b231cd49af3a986fbb1072cb74234).
Run apply_remaining_shared_morphology_cohorts.py and independent
audit_remaining_morphology_cohorts.py. Both repeats were byte-identical.

## V24: exact archived FIN/VAL comparison repair

Five incorrect candidate-to-model comparisons per projection were
removed from both rank tables. Original Académie, TLFi, Oxford, Duden,
American Heritage and Anglo-Norman Dictionary evidence keeps the
specific refining and worth-estimation readings separate from the
wrong finalis, validus, and prae- model comparisons. The positive
preferred routes and their genuine historical alternatives remain
untouched, including FIN finio and the VAL nominal versus valuer route.
No new recorded strict leader, IPM change, admission, or coverage claim.

Apply from V23 with apply_shared_historical_wrong_model_guards.py.
Use the pinned ET11 archive and dictionary sources at the exact URLs
and checksums in SOURCES. Independent all-table audit and both
byte-exact repeats are recorded in v24.

## V25: shared English source cohorts and original German luminescence evidence

New exact evidence rows: 93 main and 69 conditional; the English cohort
contains 86 and 62, and seven German scoped historical comparisons
are present in each projection. For English, bases are inherited only
from an exact currently documented native reading and literal derivation.
The German historical evidence comes from Wiedemann's named scientific
classes and exact printed page images. He explicitly proposed
Luminescenz in 1888; that does not make the modern recipient-side donor
unambiguous or establish a prior Latin verb. The elliptical Tribo-
naming does not claim that a spelled-out form is printed. The
lumineszieren historical participle observation is not a modern
borrowing or membership decision.

The original V24 dictionary pages and the V25 primary documents
are preserved in Interal_643_v24_v25_primary_sources_20261207.zip
(SHA-256 2a37ecf65429a534e43d67fe8e31aaf87bf53082fad4c7f182c6f799ce09166b).
Use V24 inputs, the pinned native caches and original queues,
apply_next_shared_en_de_cohorts.py and audit_next_shared_en_de_cohorts.py.
Both SQLite replays agree exactly. No existing table, ranking,
IPM, membership or protected decision changed in V25.
