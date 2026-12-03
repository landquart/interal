# Stage 6.4.3: model and frequency replay

Input membership review is the verified stage 6.4.2 snapshot; the input
registry and source data are read-only. The source census contains 4,362
archived model pools and 8,224 archived non-base member scopes: 7 pools have
no active member, 2,182 one candidate and 2,173 several. These are archival
candidate counts, not approved or complete current pools. There are 91 exact
existing working seed membership scopes in the frozen base, plus the
separate six exact final boundary decisions. The accepted French
`restreindre` scope previously had no archive model ID.

## Independent checks

- Verified bytes for all 23 approved frequency sources (8,250,110 rows).
  Recomputed all 12,230 existing spelling frequency profiles and compared
  source observation locators, category arithmetic and F. No discrepancy,
  category change, synthetic IPM or inferred cut-off was found.
- Recovered the pinned original LeXiK and LIFCACH files. Reverified 21 earlier
  lexical allocations. For 307 exact prior scopes a matching part-of-speech
  stratum is narrower than the published spelling aggregate. Those bounds do
  not by themselves identify a lexeme or one of its senses. Cases of missing
  rows, uncertain coverage and non-matching raw totals remain separate.
- Replayed the 5.4 model and frequency experiment. On 60 **development**
  controls, the documentary graph reused 34/34 reference model clusters with
  0 false merges and 0 false splits; this is not independent test performance.
  The replay retained its 3 earlier exact working readings and the 42
  analytical models. It had 0 final representatives once protection for the
  incomplete candidate inventory was applied.
- Reopened exact article headings in six dictionary exports for all 8,224
  archived model scopes and 492 earlier base scopes. On a narrow exact-gloss
  and explicitly directed formation check, 13 current entries were selected
  for research, eight model assignments independently supported, three
  historical first formations corrected and two retained as unresolved.
  A contemporary “equivalent to” decomposition does not outrank the documented
  historical formation (e.g. *flexibility* continues *flexible*, not a new
  first component based on the final string *-ibility*).
- Recalculated the three earlier working profiles under the same weights and
  formula. Isolated a real *sonore* / *sonnerie* model mismatch, kept
  the different *règlement* readings independent, and added *salera* as a
  documentary competitor to research rather than assuming the *salero* pool
  is complete. Verified exact French corpus allocations for *restreindre*
  (prefix *re-*, LeXiK 7.128 IPM) and *nombreux* (suffix *-eux*, LeXiK
  582.866 IPM), preserving the independent scope of every sense.
- The ranking guard requires both verified model and lexical identity,
  compares lower/upper F bounds strictly, and leaves unresolved competitors
  visible. Multiple readings of one lexeme do not sum its corpus count.
  Representative selection remains distinct from later ranking of models by
  P and from affix support.

This is a working checkpoint, not a claim of stage completion. Unknown source
coverage and unclosed model pools preclude choosing a final representative
simply because an archived list contains one spelling. Production, prior
membership, frequency formula and source locks are unchanged.

## Typed original corpora and exact first-model frontiers

The official dlexDB v1 archive member `lem.tsv` and the v2 member are
byte-identical to the pinned original lemma source. V1's annotated type member
contains only 972,348 rows and fails to reproduce most target lemma totals.
The v2 member contains 2,732,348 data rows plus its header. Exact capitalization
and the POS table reconcile to original lemma counts for 1,782 targeted
spellings; 808 of 882 reviewed German archived POS scopes have a positive
observation in the exact-case requested stratum (776 the entire raw lemma
count, 32 narrower). This is not a blanket lexeme identity grant. Five
separately reviewed German forms have new lexical bound evidence, including the
`-iv` chain `aktiv → aktivieren → Aktivierung` and `Körper → Körperschaft`.
An infinitive in `-en` alone did not validate a model for `regeln`.

The raw Lexique383 book table reconciles 1,152 of 1,279 French POS scopes with
a positive stratum, of which 150 narrow the spelling total. We compared four
additional independently bound French lexemes to publication figures and
retained uncertainty where reading identity was not established.

For French `strig-/re-`, the verified `restriction` lower F bound (24.75)
exceeds the upper bound for `restrictif` (16.82), which therefore cannot be
the representative. The remaining `restriction` and `restreindre`
intervals overlap. For `regul/-ment`, the source proves the later chain
`règlement → réglementer → réglementation`, but interval/orthographic
uncertainty precludes selecting a unique strongest reading even in the
verified finite subpool. These reductions do not drop any accepted member.

A two-source formation audit after the first pass verifies another 12 exact
documentary first-component cases and leaves six historical/sense questions
untransferred. The broader suffix-or-compound traversal screened all 8,224
archived entries: 106 modern-equivalence notations were not accepted as
historical ordering, and the 34 exact later links did not intersect the
29 narrowly bound first-formation seeds. This negative result is retained:
lowering lexeme or gloss requirements to produce more links is not validation.

### Russian original count reconstruction

The [original Sharoff frequency exports](https://ssharoff.github.io/frqc/#russian)
reproduce every one of the 52,379 approved RNC spelling values. For ruWaC,
158,437 spelling values reconcile across all literal rows and another 3,530
when restricting to the [documented POS tags](https://ssharoff.github.io/publications/2011-dialog-sharoff-nivre.pdf#page=6).
The other 520 spelling values remain explicitly unreconciled (475 plausible
raw headings with different sums, 45 missing literal headings). Exactly 828
confirmed archived Russian scopes were reviewed against each source. Across
the two sources, 1,101 observations put all reconciled frequency in the
requested POS, eleven narrow the aggregate, 116 are in the RNC's combined
adjective/adverb bin, and 428 lack a safe positive scoped observation.
For `соло`, for instance, noun observations differ from its combined
spelling total in both corpora. This does not make the base noun a derivative
or make a POS count into the frequency of one sense. No site calculation,
source weights, approved IPM, or sense allocation was changed.

### Cross-check of model, membership and corpus identity

The reproducible scope-level overlay keeps the original history of all 13,240
archival entries and 4,362 model pools. It joins a documentary chain or a corpus
bound only to the matching family, language, spelling, lexeme and sense,
without using the spelling to authorize membership. Its compact review export
contains the six exact latest owner decisions (unchanged) and new proofs.
On the joined inputs, 35 explicit scopes have documentary first-component
evidence; 16 have a separately validated lexical frequency interval. A
dictionary finding is not necessarily an assignment to a unique model key.
The original six-language corpus, all old membership decisions and original
labels are retained. The scope proof distinguishes action `animation` from
agent `animator`, but relates `flexible` and `flexibility` to one first
formation. Sources: [Oxford animation](https://www.oxfordlearnersdictionaries.com/definition/english/animation),
[Merriam-Webster animator](https://www.merriam-webster.com/dictionary/animator),
[Merriam-Webster flexible](https://www.merriam-webster.com/dictionary/flexible)
and [Merriam-Webster flexibility](https://www.merriam-webster.com/dictionary/flexibility).
The overlay intentionally does not certify a global representative based on a
local model or the nominal size of an archived pool.

### Independent directed classical routes

Reopened all 8,224 archived candidate scopes through the pinned
[Lewis & Short edition](https://github.com/PerseusDL/lexica/tree/1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex/lat/ls).
There are 1,166 uniquely bound native readings with a structured Latin mention.
The strict route traverse recovered 171 directed classical chains and separated
17 cases marked as alternative or comparison. The French `nombreux` stays
bound to French `nombre + -eux`; a Latin comparison is not a new first model.
An explicit lexical pivot, rather than an ending rule, proved 42 archival
first-component scopes (41 newly recorded in this overlay): 76 total scoped
first-component records and 46 explicitly keyed research groups. Examples
include Italian `finale` and `finalità` (shared `fīnālis` pivot) and separate
English `nature` and `nativity`. The auditory adjective is held because sources
differ on whether the agent step is independent in this exact reading.
The model proofs do not repair missing corpus allocation by fiat.

### WaCky original releases and renewed model frontier

Four [original WaCky unigram files](https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists)
were downloaded and hashed. The Italian reconstruction matches 115,937 of
116,014 approved spelling totals; French matches 119,651 of 119,708. The
English and German bytes were verified but the available transformation did
not reproduce the locked tables, so no replacement values were used for them.
The original files do not contain parts of speech. An [independent tagged
itWaC view](https://github.com/franfranz/Word_Frequency_Lists_ITA/tree/4b4b59762e5e4480af1f8e9a4f4131c9201cea47)
shows why spelling totals alone mislead: the noun view has 69,353 unambiguous
surface-form counts for `finale` and 115,011 for `finalità`, reversing the
aggregate spelling comparison. The tagged view has a different processing
boundary and known surface-to-lemma duplications. The scoped counts are
diagnostics only, not substituted IPM or a claimed representative.

Reopened saved sources for 21,892 candidate pairs across five priority
models. The 195 focused outputs retain references outside the archive without
granting membership. Italian `finalista` is documented as `finale + -ista`,
while French `déréglementer` explicitly references `réglementer`. Both reach
already documented historical bases but need exact-scope membership/frequency
checks. In English, `sanitation` and `sanitize` have documented later routes
from `sanitary` and `sanity`; a modern variant or inflection is not silently
made an extra candidate. These findings do not justify closing any of those
five pools.

### Reopening original localized lexical evidence

An exact title and POS were queried together but never accepted as the lexical
identity alone. Reopened all 8,224 archival records against the pinned German
and Russian editions, recovering 704 exact original source slots previously
unbound in the newer English-language descriptions. The crosswalk preserves
the original raw checksums, line and sense-slot positions. Extending only
independently attested Latin pivots from those slots proved 13 additional
first formations (89 total exact scope proofs, 56 explicit research models).
The old `animation`/`animator` conflation is present in the source labels;
the frozen archive already separates them, and the documentary evidence
independently confirms that separation.

The frozen Stage 3.3 Decimal oracle independently reproduced every one of
the 17 actual source-bound F observation lanes across 16 exact lexemes with
no discrepancies. The established synthetic arithmetic suite separately
passed 900 F cases, 180 affix-support cases, and 150 P-ranking comparisons.
These arithmetic checks do not substitute for an independent linguistic
acceptance test or certify any globally complete model pool.

### Exact originally cited Romance readings and model triage

Verified three more older dictionary editions by original file checksum and
reopened cited lines in French, Spanish and Italian. This recovered an exact
original lexical reading for another 2,297 archival scopes that had neither
a unique English gloss binding nor an already recovered German/Russian
anchor. An unrelated identical spelling, a word inflection, and multiple
equally matching slots were kept separate. With the independent Latin chain
check, 32 more first formations were documented: 121 exact scoped records
and 80 research model keys in total. Corpus proof was not inferred from this
word-formation evidence. The exact 16 lexical intervals remain within the
same approved configuration and their independent arithmetic receipt is
unchanged.

The new bound screen inspects each documented model against its own recorded
family and language, keeping known competing scopes and unresolved
possibilities visible. In four model groups it has a positive verified F
floor; in nine scope/model comparisons, the conservative competitor ceiling
is already strictly below that floor. This is a review priority, not exclusion
from the catalogue or certification of a complete search horizon.

### Complete original English archive, serial derivation, and BNC

Recovered the [full exact English Wiktionary export](https://kaikki.org/dictionary/rawdata.html)
that the older archive cited (3,082,476,978 compressed bytes, exact SHA-256
`5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291`).
The pinned original English and the five other original editions are now
available for citation-led review. The 2,099 previously unresolved scopes
yielded no further unique exact-gloss match in the English original after
the localized recoveries. This is a measured lexical identity limit, not a
missing file or evidence of absent lexemes.

[All six MorphyNet derivation files](https://aclanthology.org/2021.sigmorphon-1.5/)
were replayed by their exact source checksums (2,028 same-family word/POS
links). MorphyNet is extracted from Wiktionary, so its entries locate
morphology rather than supplying independent historical proof.
Exact current dictionary attachment and a separately documented earlier model
supported 13 later derivatives without creating additional first models.
For example, `temporarily` retains the earlier `temporarius` formation via
`temporary`. Fourteen possible independent prefix structures stay open
pending earliest formation review. The integrated count is now 134 exact
first-component records and 80 explicit research models.

Recovered the [original BNC surface table](https://github.com/ssharoff/robust/blob/0c167487798b804c9128f4bf35558ea8fc1772df/bnc-clean2.num)
and independently matched it byte for byte to the earlier working input.
One literal raw count reproduces the locked aggregate for 57,919 of 79,804
approved entries. The other cases are explicitly distinguished from actual
missing frequency. The source carries no POS, and neither surface equality
nor arithmetic equality can allocate its total to an exact lexeme.

### Independent root prefixes and positive POS upper bounds

Stage 4.8 gives a documented independent prefix precedence for a root model.
This is not triggered by surface text or an inferred modern reanalysis.
Six native formations and four historically documented borrowed forms were
verified in their exact scope. For example, `formal` and `informal` no
longer share the same documented first model; `immortel` and `immortalité`
share the earlier negative Latin branch, not the unprefixed `mortel`
branch. See [immortel](https://www.dictionnaire-academie.fr/article/A9I0276)
and [immortalité](https://www.dictionnaire-academie.fr/article/A9I0275).
The comparison against the frozen archive reveals five real over-merges;
all scopes remain catalogued. The joined documentary count is 144 scopes
and 89 explicit research keys.

Positive POS counts from five reconciled source tables tighten the weighted
F ceiling of 308 exact archival scopes. The calculations for all 338
affected scopes were independently recomputed with the Decimal oracle.
A narrower POS bin is only an upper bound, not a newly certified lower
frequency or a frequency for one sense. The ranking screen checks these
bounds but does not claim any further resolved comparison or a closed model
pool on that basis; spelling variants and unreconciled cases are retained.

### Corpus identity for 21 additional researched lexemes

Reviewed the conventional dictionary heads for 21 separately indexed
lexemes: nine in French, seven in Spanish and five in German. Thirty
reconciled corpus source records were bound to these exact lexical identities.
For example, the Spanish `vocal` profile uses only the adjective stratum, and
the French `curiosité` profile does not assign separate invented frequencies
to the feeling and the thing that evokes it. See the exact dictionary and raw
count locators in the lexical profile file. The frozen Decimal oracle now
matches all 38 actual profile observation lanes, spanning 37 lexical scopes.

There are verified positive F lower bounds in 23 of the 89 researched model
groups. The comparative screen excludes 29 scope/model pairings from observed
competition (formerly nine) without deleting their membership or changing
their original spelling totals. No globally complete model inventory has yet
been certified.

### Exact lexical intervals, full-source candidate pilot and bounded builder audit

Seventeen more reviewed lexical profiles use original typed source evidence.
French adjective profiles (e.g. `final`, `curieux`, `mortel`) never inherit
the frequency of the homographic noun. The German `natürlich` adjective
receives its original attested contribution without treating the rest of the
discourse-adverb usage as counted for the selected scope. French `nature`
uses the book stratum only; the unreconciled wiki amount is not transferred.
There are 54 exact scoped intervals in total (55 actual source-profile lanes
verified against the independent Decimal arithmetic) and 29 models with a
supported positive lower bound. Sixty-four scope/model pairings are already
dominated in the current archive screen. This does not imply complete pools.

The French `sanitas` test scans all 7,497,189 rows of one original pinned
edition, supplementing 4,402 saved search words. 119 exact article heads
contain a target ancestry term and 124 entries were reviewed as candidate
scopes. An etymological translation of `santé` is not a derivative, and
unrelated initialisms are not promoted. In the observed confirmed subpool,
the `santé` lower F bound (47.24) exceeds the `sanitaire` upper bound (37.65).
The word-family history is documented in the Académie articles for
[santé](https://www.dictionnaire-academie.fr/article/A9S0401) and
[sanitaire](https://www.dictionnaire-academie.fr/article/A9S0379).
`sanité` and `sanitariser` still have unresolved admissible-frequency
lanes, and the pilot does not certify a complete global candidate horizon.

The [original publisher subtitle dumps](https://github.com/hermitdave/FrequencyWords/tree/525f9b560de45753a5ea01069454e72e9aa541c6/content)
for all nine subtitle sources were recovered. 5,824,172 of 6,332,150 approved
spelling values reproduce a literal original surface count at six decimals
under the strongest candidate divisors used in the replay. These are
diagnostics, not a substitute lemmatizer or a lexical-sense count.

A no-write dry-run of the stable candidate builder also passed 12 small
samples (1,000 and 5,000 items for each of six languages). This is a bounded
technical audit only, not a full-scale experimental or production build.

### Exact Russian scope and complete archive retention audit

Rebound the original RNC and ruWaC noun counts for `окуляр`, `финал`,
`аудитор`, and `курьёз`. The latter has an explicitly checked corpus-only
`курьез` spelling, [documented under the lexical head with ё](https://lexicography.online/etymology/%D0%BA/%D0%BA%D1%83%D1%80%D1%8C%D1%91%D0%B7),
without a generic е/ё merge of unrelated readings. There are now 58 exact
lexical F scope bounds, including 59 independently recomputed observation
lanes; 72 strict known weaker pairings and 33 models with a positive F floor.

The original [frWaC](https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists)
table contains ten exact lowercase `sanité` lemma counts and one unaccented
case variant; the [subtitle original](https://github.com/hermitdave/FrequencyWords/tree/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/fr)
has four exact literal occurrences. These data do not set the absent
approved book/web contributions to zero. The exact spelling `sanitariser`
was not found in the three original feeds checked here, still without
inferring the absence of the underlying lemmatized corpus reading.

The archive acceptance audit counts 4,362 model pools and all 8,224 old
active model scope references, retaining the identity of all 13,240 source
entries, all six latest exact boundary decisions and the separate 88 prior
owner-confirmed catalogue entries. Coverage is broken down by language
and archived type. Comparison with former model labels is not independent
quality evaluation. The older external test freeze has no authorized
certified sample, and it was not opened. The whole stage is not accepted:
no globally complete candidate pool or representative was proved.

### Directly documented native derivatives

Examined 3,001 originally cited scopes for directly documented derivation
from an exact same-language base. Verified six of eight new narrow leads
with primary dictionary articles: [serviette](https://www.cnrtl.fr/etymologie/serviette)
uses historically documented `-iette`, [tenable](https://www.cnrtl.fr/etymologie/tenable)
uses `-able`, [dignement](https://www.cnrtl.fr/definition/dignement) uses
`-ment`, and [nutriente](https://dle.rae.es/nutriente) is the lexical
adjectival formation in `-nte`. [Puriste](https://www.cnrtl.fr/definition/puriste)
and [purisme](https://www.cnrtl.fr/etymologie/purisme) are independent
formations of `pur`; the older archive had them incorrectly grouped.

The exact anatomical [tendon](https://www.cnrtl.fr/etymologie/tendon)
reading has a separate possible Greek route, and [nutritivo](https://dle.rae.es/nutritivo)
has an independently verified lexical entry without a separately certified
earliest suffix in the references reviewed. Both remain open.
There are now 150 first-formation scope proofs and 95 research model
keys. Five of the six newly proven candidates have separately reconciled
typed lexical corpus data (63 total lexical intervals, 64 independently
recomputed actual observation lanes, 38 positive-model floors).

### Original CORPES POS evidence and Spanish model boundaries

The [official alphabetical CORPES lexical frequency source](https://www.rae.es/corpes/assets/rae/files/corpes/diccionario_frecuencias_corpes_alfa.tsv)
is recovered in its exact current published archive. The literal sum of the
grammatical-category rows reproduces 101,435 of the 101,459 approved lookup
amounts; 24 unreconciled spellings were not transferred. Positive labeled
strata reconcile for 1,260 exact archived cases. For [nutriente](https://dle.rae.es/nutriente)
the original adjective stratum is 0.266148 IPM, rather than the combined
spelling amount 19.059449. The additional partial-of-speech observations
tighten the independently verified weighted upper bound for 491 archive
scopes total across all available typed corpora. The number is a bound
narrowing, not a sense-level occurrence count.

The approved noun [auditorio](https://dle.rae.es/auditorio) continues the
Latin agent branch via the substantivization of `auditorius`, not the
action branch `audición`. In the currently observed agent subpool,
`auditor` is dominated; both `auditorio` and `auditoría` remain viable
because their F intervals intersect. By contrast, the French ancestor of
[evaluar](https://dle.rae.es/evaluar) has a [historically independent é-](https://www.cnrtl.fr/etymologie/%C3%A9valuer)
on `value`. Both `evaluar` and `evaluación` are removed from the observed
unprefixed `valor` model comparison, not from the family.

The audit now preserves 153 documented first-formation scopes, 96 explicit
research model keys, 67 scoped lexical F intervals and 68 independently
recomputed observation lanes. There are 104 strict archive ceiling
comparisons and one additional exclusion from the POS-narrowed ceiling;
the global candidate acceptance gate remains open.

### Out-of-archive model competition and English control

The older *valor* group conflated another independent nominal pivot.
[Corominas](https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/valer.html)
documents *valioso* under *valía*, and [RAE](https://dle.rae.es/val%C3%ADa)
traces *valía* directly to *valer*. The corrected archival subpool leaves
only *valor* able to win among those archived entries. A further pass over
1,019,825 original Spanish dictionary rows focused on two competitive
models and checked 64 scopes. It found a genuine non-archived challenger,
[valorar](https://dle.rae.es/valorar), explicitly derived from *valor*.
Its verb rows are measured at 62.968423 IPM in CORPES and 49.060586 IPM in
LIFCACH. The other three source lanes remain bounded; F is [39.337, 64.494],
overlapping the archived incumbent [56.051, 100]. This does not confer
normative membership or certify a representative.

The [full Oxford BNC XML edition](https://hdl.handle.net/20.500.14106/2554)
was scanned across 4,049 texts. In a 45-head control only eight matched
both frozen original count comparisons. The alternative POS-tagged
representation is therefore useful as a diagnostic, but is not
interchangeable with the approved frequency source and does not overwrite
its evidence. The positive archival proof totals are 154 first-formation
scopes, 97 research model keys, 68 scoped F intervals and 69 independently
recomputed actual observation lanes. Of 108 strict spelling-based upper
bound comparisons plus one additional POS-upper-bound exclusion, none
closes the global candidate inventory.

### Reconciled English lexical lanes and systematic reverse search

The [spaCy English lookup table](https://github.com/explosion/spacy-lookups-data)
improves exact frozen spelling reconciliation from 57,919 to 65,509
word rows; the remaining global divergence is recorded. For eight of the
45 BNC control headwords every contributing raw spelling count separately
matches the tagged XML breakdown, the entire approved IPM reconciles, and
only one part of speech occurs in the XML. For seven of those heads,
a current [independent dictionary article](https://www.merriam-webster.com/dictionary/animator)
and exact archived membership justify binding the aggregate to one
lexical entry. This includes *animator* (23 singular + 17 plural tokens,
0.417553 IPM) without treating the artist sense alone as 0.417553.
*Credibility* lacked the required same archived documentary model scope
and no new membership was granted. The independently verified totals are
75 exact lexical F intervals, 76 actual observation lanes, 47 positive
model floors and 115 strict archive spelling comparisons plus one
POS-narrowed comparison.

In all six finite source exports the generalized reverse lookup screened
96 documented working models. It found 124 word/POS/model leads, including
97 outside the old archives and ten missing even from saved proposal
routes. Documentary templates, not letter sequences, identify the leads.
For example [Treccani](https://www.treccani.it/vocabolario/vocale1/)
confirms *vocalmente* under the adjective *vocale*. Replayed reviewed
spelling ranks for the 97 outside archive leads use 20 approved sources;
for ten leads the strict upper bound could not overtake the known model
floor even if later membership is verified. The rest are not assumed
uncompetitive. No lead was automatically admitted and no finite dictionary
scan claims a globally complete model.

A second reverse scan independently widened the input seeds beyond the
already documented models: 387 exact eligible archived base scopes in
88 families across six editions yielded 742 ordinary word/POS/family
leads. Of those, 678 were outside the archive and 98 were also outside
both saved proposal layers. These are independent counts for that scan
and must not be added to the preceding scan without deduplicating scope.
No derivation is accepted merely because an etymology template mentions
a word that shares the selected spelling; the earliest formation and
specific archival lexeme still must match.

### First reconciled Italian lexical lanes; prior component proofs made rankable

The approved Italian unigram was tied to the original [itWaC release](https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists).
The corpus original used the [Morph-it lexicon](https://docs.sslmit.unibo.it/doku.php?id=resources:morph-it)
for Italian lemmatization; the recovered 0.48 publication supplies a
separately checked morphological control (505,074 rows). Six narrow
feminine nouns agree on lexical identity across that control, two original
dictionary editions and the reviewed Treccani article, with one exact
case-preserved original unigram and numerically reconciled approved
IPM apiece: *audizione, curiosità, finalità, mortalità, negazione, validità*.
For example [finalità](https://www.treccani.it/vocabolario/finalita/)
is 88.795951 IPM as a lexical noun, not as an individual sense.
The untyped original aggregate is not allocated to *uditorio*,
whose adjective and noun are separate, or *vocale, mortale, finale* and
the uncorroborated normalized *negazionismo* row. The earlier independent
typed corpus approximation is not substituted for the original unigram.

The reverse search plus a separate checked dictionary gives ten already
documented component proofs stable working model identities. This keeps
[dentiste](https://www.cnrtl.fr/etymologie/dentiste) and
[dentier](https://www.cnrtl.fr/etymologie/dentier) separate and isolates the
original Latin *co-* in [coexister](https://www.dictionnaire-academie.fr/article/A9C2816).
French exact POS corroboration adds seven frequency profiles. There are
now scoped lexical frequencies for all six languages: 86 scopes,
89 independently recomputed observation lanes, 107 documented model
keys and 60 positive model floors. The current old scope comparison
rules out 147 ranking candidates strictly and one via an independently
narrowed POS bound; at the latest floors 15 of the 97 separately screened
outside archival leads cannot overtake their model's incumbent floor.
The complete cross-source horizon and globally certified representatives
remain open.

### BNC omissions traced back to the original document-level ledger

Recovered the author's [pinned per-document occurrence ledger](https://github.com/ssharoff/robust/blob/0c167487798b804c9128f4bf35558ea8fc1772df/bnc-doc.num.xz).
All 109,083 published raw word-form rows reproduce both their pre-adjustment
frequency and the number of contributing documents. The public raw
wordlist equals exactly the subset with a minimum of four documents:
109,083 eligible, none omitted above the cutoff. Within 2,683 retained
English exact-spelling scopes, 124 literal spellings were omitted only
by that cutoff, whereas 87 are not in the original *word-form* rows at all.
For example *audiometric* occurs ten times in two documents and is omitted,
not absent from BNC. Anonymous document lengths are not document IDs.
The ledger provides no POS, assigned lexeme or newly authorized IPM;
neither diagnostic is interpreted as zero lemma frequency.

### Archive-only ranking no longer hides outside competitors

The cross-source comparison keeps archived and external scopes separate.
Only four of the 107 documented working models have exactly one apparent
leader and no unresolved comparison within their archived family. None is
safe to treat as closed. The additional targeted localized Spanish and
Italian pass covers 1,824,913 original entries and reopens the two
*auditiō* action branches independently of the agent branch.

- The common Italian noun [radioaudizione](https://www.treccani.it/vocabolario/radioaudizione/)
  is explicitly compounded from the noun *radio* and *audizione*. One
  approved web spelling observation exists; the total is too open to rule
  out conditionally. [Iperacusia](https://www.treccani.it/vocabolario/iperacusia/)
  only glosses a **Greek** component as *audizione*: it does not evidence
  a Latin *auditiō* route.
- The distinct Spanish verb [audicionar](https://www.collinsdictionary.com/es/diccionario/espanol-ingles/audicionar)
  occurs in original CORPES as a verb, but its precise route and frequency
  inventory are not yet settled in the combined candidate census.
- Previously identified *valor → valorar* and the French *sanité* and
  *sanitariser* cases are explicitly represented in the combined frontier,
  so neither *valor* nor *santé* gets an accidental closed-pool label.

An outside lead is not an accepted additional member. No certified
representative or production configuration is changed.

### Exact normalization behind the Spanish mixed-source wordform list

Recovered the original [OpenSLR Spanish corpus wordlist](https://www.openslr.org/21/)
and both processed layers. The filtered pre-lemmatization table yields
101,981 physical wordform rows (minimum 100) and a shared integer
denominator of 972,972,054 conserved in the approved 64,322-row Stanza
lemma table. All printed pre-lemma wordform IPMs round-trip exactly.
Most post-lemma rows also round-trip, with micro-IPM differences expected
from summing values already rounded at the wordform stage. The 36 raw
lower-case *audicionar* tokens do not meet the 100-token input cutoff;
the approved omission does not establish an actual lexical zero.

The headword values for *valor* and *audición* reproduce the sum of the
two relevant cleaned singular/plural wordform rows. That numeric equality
does not allow the entire corpus count of *valores* or *audiciones* to
be assigned to nouns: such forms can also belong to verbs, and the
original Stanza converter saw each token in isolation. Only the lower-case
singular mass is conservatively scoped in the separate diagnostic.
The potentially stronger bounds continue to overlap the observed
competing scopes. No assumed POS tag, corpus-derived membership, weight
or accepted lexical allocation was changed.

### Italian outside candidate: original corpus attachment, not imputed zeros

For *radioaudizione*, the original itWaC list has 149 occurrences under
the literal singular and one uppercase plural under a different raw
spelling. The approved singular spelling lane, 0.095559 IPM, reproduces
from its raw locator and the frozen denominator without folding the
plural into it. The two original OpenSubtitles public word-form lists
(602,297 and 798,017 rows) show no spelling under the scoped
*radio(-)audizion-* family, and the reviewed public Italian spaCy lookup
contains no additional input mapping to the target. If those public
occurrence exports were conclusively linked to both frozen approved
subtitle representations at lexical scope, the resulting upper F
would be 0.799571 rather than 50.799571. The broad approved-source
interval remains unchanged pending complete transformation evidence.

### Actual whole-input Stanza replay

Replayed all 101,981 approved preprocessed Spanish wordforms with a pinned
[Stanza](https://stanfordnlp.github.io/stanza/) 1.10.1 Spanish model and
the earlier recorded singleton conversion method. Of 64,322 frozen
lemma rows, 60,553 match their reconstructed IPM exactly. This does not
establish the original archive-wide model version; different quantities
for *auditorio, evaluar* and *valorar* are held rather than replaced by
the replay. For the ordinary nouns *audición, auditoría, evaluación,
valor*, exact total contributor agreement plus the lower-case singular
source records identifies narrower positive lower bounds. The full
approved lemma IPM remains an upper bound, not a POS prediction forced
onto raw tokens. These four identified singular proofs have not yet
changed the integrated ranking or its open global horizon.

### Four conservative Spanish source floors enter the ranking

The four exact singular noun intervals described above now enter the
existing per-source score inputs and were rechecked using the independent
Decimal oracle. This changes neither model membership nor the configured
weights. For instance, *valor*'s lower F rises from 56.050865 to
56.716085, still below *valorar*'s upper F 64.493622. The adjective and noun
homographs continue to keep their existing more restrictive proofs. Global
totals remain 86 lexical scopes and 89 independently recomputed observation
lanes, because these strengthen four older lanes instead of introducing
new scopes. The four archive-only leaders still have outside contenders.

For French *sanité*, summing the original frWaC spellings *sanité* and
*Sanite* yields a scoped candidate-input ceiling: if independently
confirmed as the full original lemma preimage, F could be bounded by
33.478753, below *santé*'s current lower F 47.240840. The method does not
impute a neutral zero to *sanitariser*, whose spelling is absent from
this exact observed ledger. This is a sensitivity estimate, not an
accepted frequency transfer or a certified choice.

### Exact original conversion releases; two outside challengers ruled out

Recovered the historical subtitle lookup package and its source converter.
The independent replay rebuilds all five original pre-filter tables
byte for byte (two Spanish, two Italian, one French), then reconciles the
frozen post-filter named records rather than treating the transformation
as identity for every row. Stanza 1.12.2, the public version available at
the June 2026 conversion date, independently reproduces the entire
Spanish SLR21 approved output byte for byte (64,322 entries; SHA256
`dadd74f3d1f788a594ba92d304445f1ee0ddec1b04f0cdd882f4cdda7afa95e2`).
The 101,981 source contributor assignments are reproducible; the
isolated-word POS predictions still are not real token-level tagging.

This closes two concrete outside **comparisons**, without asserting a
closed candidate inventory or granting memberships:

- Spanish *audicionar* has F at most 17.864 versus *audición* at least
  19.117 in the observed source competition. The original regular
  spelling envelope retains ambiguous plurals and clitics. CORPES has a
  verified verb record; LIFCACH labels its matching spelling a noun,
  so the latter is not counted as positive verb frequency.
- Italian *radioaudizione* has F at most 0.800 versus *audizione*
  at least 30.720. Both complete original subtitle releases were
  independently replayed through the historical lookup and definitively
  lack candidate wordforms; the relevant web spelling is 0.095559 IPM.
  This is a proved source-specific absence, not a default missing-value
  zero or a claim that Italian speakers never use the word.

The cross-source working result therefore has two archive-unique
leaders whose **observed** outside challenger is strictly weaker,
two archive-unique leaders with still-open challengers, and 103 model
rows with unresolved or multiple archival candidates. No globally
complete model pool or representative is certified; production remains
unchanged.

### Stronger internal SLR21 evidence; French outside envelope widened

The exact whole-input SLR21 replay now supports nine more precise
lower-case lexical input bounds in the experimentally reviewed model
scopes. Only the appropriate known dictionary category earned a lower
bound from the matching original source wordform. *Auditorio* and the
other documented or potential mixed POS homographs remain held in this
corpus; the figures do not purport to verify single senses.

The complete native frWaC release and the independently reconstructed
French subtitle transformation put the known outside *sanité* and
*sanitariser* within exact source-conditioned upper F limits 33.478753
and 33.372992, respectively, below the working *santé* lower bound
47.240840. The unknown book observation stays unknown. The broader
verb envelope even counts the observed *sanitarisée* participle and
all other original *sanitaris-* spellings conservatively, rather than
mistaking the absence of a literal infinitive for an absence of the verb.

The broader scan also establishes new external evidence of
[*sanitarisation*](https://doi.org/10.1684/sss.2018.0118) and
[*sanitariste*](https://stm.cairn.info/revue-sciences-sociales-et-sante-2007-1-page-5)
in ordinary scholarship. Their correct ancestry, scope and frequency
are not inferred from the shared spelling. They remain open outside
candidates for the French model while the two already quantified
comparisons stay closed. No complete worldwide inventory, confirmed
new membership or production change is asserted.

### Terminal clitics are not lexical suffixes

Crossed all 98 outside saved-proposal leads with the approved corpus set.
Thirty had both an explicit-looking formation edge and a positive recorded
spelling. Eleven of them were Italian wordforms bearing an enclitic, not
new lexical derivatives. For instance *darmi* and *dargli* continue *dare*
and *morirne* is a form of *morire*. The exact [Morph-it](https://docs.sslmit.unibo.it/doku.php?id=resources:morph-it)
verb/terminal-pronoun interpretation is checked against each exact
documentary route before allowing model discovery. None of those
form-only rows is discarded from raw frequency evidence or mistaken for an
independent model. The exact homographic adjective
[*referenziale*](https://www.treccani.it/vocabolario/referenziale/) is not
removed merely because another morphological reading is pronominal.

The existing archival scopes [*astenersi*](https://www.treccani.it/vocabolario/astenere/)
and [*astensione*](https://www.treccani.it/vocabolario/astensione/) remain
derivatives: their first historically independent formation in this
family is Latin *abs-*, and Italian pronominal *si* is transparent for
that model. The noun *astensione* additionally has an exact lexical itWaC
count of 21.186481 IPM. The archive now has 156 documented first-component
scopes, 108 working model keys, 87 lexical frequency scopes and 90
independently recomputed observation lanes.

After the form gate 19 positive direct candidates were left for
documentary review; ten independently verify a directional derivation.
Two outside adverbs additionally have exact scoped frequencies:
[*strictement*](https://www.dictionnaire-academie.fr/article/A9S3022)
[F 24.152, 40.227] and
[*strettamente*](https://www.treccani.it/vocabolario/strettamente_%28Sinonimi-e-Contrari%29/)
[F 31.032, 45.327]. They were saved as **separate experimental working
hypotheses** with exact approved family base, resolved grammatical
category, and independent Decimal check; they are not part of the
archival 87-scope count or the normative index. No candidate inventory
is asserted complete and no release configuration is changed.

### Scope-safe comparison of the two later French leads

The named *sanitarisation* and *sanitariste* candidates are retained as
lexical attestations but their origin need not be settled to make the
observed frequency comparison. Overinclusive original *sanitari[sz]-*
envelopes across the pinned subtitle, native frWaC and LeXiK releases
remain strictly below *santé* even with the books category still unknown.
Three of the four observational archive-only leaders now have all
**currently identified** outside challengers below their verified floor.
The *valor* versus *valorar* competition still overlaps, and none of
the four inventories has a complete-candidate certificate.

A separate OpenSubtitles 2016 diagnostic recovers the archived Spanish
ZIP64 directory (268,303 entries) and mirrors the original public
FrequencyWords first-document-per-directory rule (76,142 selected film
directories). A bounded verified read of 1,173 XML documents retains the
original case and finds 319 literal *valor* tokens, 309 lowercase.
The samples do not establish the whole archived corpus identity or an
IPM adjustment. Exact full replay of the original title-deduplicated
archive is separately tracked; neither a later monolingual export nor an
individual sample is silently substituted for a frequency source.

### Same-lexeme interval guard

When two independently verified readings identify the same exact lexeme,
their frequencies are not two values to add or average. The scope gate
now intersects their two valid bounds. If the intervals are incompatible,
it preserves every archived scope and explicitly blocks representative
selection rather than concealing the inconsistency inside a wider union.
Different lexemes and genuinely unbound identities continue to compete
separately. Targeted controls exercise both overlap and contradictory
inputs; replay of the current 108 archival working models retains all
members and introduces no incompatible claims.

### Full XML replay and morphological near-neighbor disambiguation

Read all 76,142 first-film XML selections from the exact public 2016
Spanish subtitle archive with ZIP member checksum validation. The
original FrequencyWords recipe lowercases and deduplicates by film
directory. Replaying the first-file order in the presently available
archive yields 22,884 values for *valor*, against the canonical 22,915.
Twelve of thirteen independent wordform control counts also differ;
this is an original text/order diagnostic, not exact equivalence.
The text does make 6,033 lower-case *el valor* contexts observable.
The frequency proof would require only 1,296 scoped tokens to order
*valor* above *valorar*, but the archive-to-approved discrepancy
prevents transferring even a provisional new source lower bound
without proving the selected scope. A separate single-file-title
control removes the variable file-order decision and is pending.

A focused pass checked both required language packs of GLeMM and
approved MorphyNet rows near the two *auditiō* action models. The
new Spanish *auditivamente* route enters through
[*auditivo*](https://dle.rae.es/auditivo), not the action noun; the
separate Italian [*radioauditore*](https://www.treccani.it/vocabolario/radioauditore/)
contains *auditore*. Using *radioaudizione* as a morphological analogy
does not make it the lexical donor. These are first-model
disambiguations, not exclusions from validated families.

### Source lineage gate and current acceptance ledger

In 18,988 films from the 2016 archive which have only one possible
subtitle file, case-preserving XML contains 1,454 *el valor* contexts.
The threshold for the *valor* lower bound to beat the observed *valorar*
upper bound would be 1,296. File order cannot explain the count in this
subset, but the available corpus package is dated April 2018 whereas the
[original source count appeared in August 2016](https://github.com/hermitdave/FrequencyWords/commit/b4618471a851365c64a5f81a6bf3990fdc72ab00).
The shared release label does not prove version equality. A separate
2018 XML production archive predates the
[February 2019 raw Spanish count](https://github.com/hermitdave/FrequencyWords/commit/bd9e23103f0a7f89b4c604ecf8638e6f62ee0211);
its exact corpus replay is independent and must pass before any
case-conditioned count is applied to that frozen source.

The explicit current acceptance report accounts for all 4,362 archival
groups and preserves 8,224 linked active archival members alongside all
protected decisions. It distinguishes complete approved source-file
and arithmetic replay from incomplete linguistic model attribution,
pool completeness and blind scientific evaluation. Three currently
observed archive-only leaders have weaker identified outside competitors;
their configured source horizons are still held open. It separately
tracks the two fully sourced experimental outside adverbs. The frozen
independent evaluation authorization is not present, and development
controls do not substitute for it. This does not certify a finished
model selection or change production.

### Documentary candidates with additional positive original frequencies

Six more outside candidates passed independent lexical-scope and
direct nondeformation checks on the documented existing national bases:
French *déshériter* and *démesure*, and Italian *conoscitore*,
*lumeggiare*, *lumicino* and *strettezza*. Among the approved sources
their verified literal/typed rows provide eight positive lexical source
instances. Archive-first source constraints and exact source weighting
remain unchanged; all six F intervals separately replay with the
independent Decimal oracle. Together with the two earlier adverbs there
are eight outside experimental candidate scopes, kept apart from the
archival 87 frequency profiles. Both initial and follow-up outside
outputs preserve normative memberships and do not select representatives
without a complete working candidate inventory.

### Complete Spanish 2018 XML replay and German *ag* branches

The official 2018 subtitle archive, pinned by archive identifier and
per-member ZIP checksums, covers 91,738 original first-film subtitle
selections and reproduces all thirteen raw control counts exactly.
For the ordinary noun *valor*, 7,165 adjacent definite articles plus
lowercase word within a single XML token sequence supply a positive
source floor (16.986550 IPM; 421,804,322 historical denominator).
Other occurrences of the
spelling and specific dictionary senses were not assigned to that
bound. The source floor is divided by the historical corpus denominator
and applied only to the 2018 subtitle lane; the 2016 mismatch is still
held. *Valor* has F at least 73.616684; the observed exact *valorar* candidate
has F at most 64.493622. The model candidate inventory remains open.

The German *ag* family had seven previously unbound exact lexical
scopes with independently documented historical chains, yielding six
separate first branches. *Agent* and *Agentur* retain the same early
lexicalized agent formation; *Akteur* is from the distinct āctor branch.
*Aktion* is the action noun; *Reaktion* and *Transaktion* retain
documented independent historical prefixes. The lexicalized Latin
gerundive yields the separate *Agenda* branch. [Kluge's dictionary
preview](https://api.pageplace.de/preview/DT0400.9783110223651_A37185488/preview-9783110223651_A37185488.pdf#page=91)
and Duden's exact entries supply the historical distinctions; they
do not establish corpus counts. Separately, all seven exact
case-sensitive dlexDB noun bins reproduce the original lemma total.
No named membership was removed or added; neither new model keys
nor narrowed lexical frequencies assert overall pool completeness.

### Donor prefix cross-check across ten German roots; Spanish *nutritivo*

Eleven exact documentary German scopes use independent historical *ad-*
or *ab-* before later lexical transformations. The re-analysis stores
the exact Lewis & Short donor head and archive-record digest, the
printed allomorph and a current German historical source. The older
prefix survives the later participial or nominal formation; *absolut*
and *Absolution* are one German root-model branch. *Attraktion* has
a separately documented grammatical homograph. Its shared noun
frequency was not allocated to the attraction reading without a
conservative source trace.

The University of Barcelona's [DiCCA-XV](https://stel.ub.edu/diccaxv/listings/NeologismsIndex/page%3A232/myLanguage%3Aes)
explicitly traces the Spanish adjective *nutritivo* to *nutrir* and
distinguishes it from independently borrowed *nutrimento*. The
original CORPES adjective row allows a separate current lexical
frequency bound. This resolves the former documentary hold for
*nutritivo*, not the parallel alternative for French *tendon*.


### Targeted official Pfeifer headword and donor review

The [Pfeifer headword inventory](https://doi.org/10.5281/zenodo.14013687)
contains 24,461 publisher-locked locators. Matching exact German
archival text yields 447 previously unassigned-to-a-model active
member scopes, comprising 431 distinct heads; non-retained ledger
rows are counted separately. Sixty higher-priority exact articles were
read from the publisher. A current article locator or a related spelling
is not itself a derivation, and article text is not redistributed.

Seven entries were independently linked to their historical source
and the exact earlier Latin prefix, with current readings and
case-sensitive dlexDB data reconciled separately. For example,
*attraktiv* and *Attraktion* both retain the *ad-* branch via *attrahere*,
but the separate grammatical reading of *Attraktion* still prevents
transferring the whole noun bin. No word was removed from the index.


The subsequent suffix pass fixed ten more archival readings across nine
German model keys. *Schriftlich* retains the earlier noun's old *-t*
formation; *-lich* is not the first meaningful component. The adjective
*alternativ* and the noun *Alternative* go back to the same earlier
Latin *alternus* formation, despite separate current corpus bins.
*Nation*'s historical nominal formation is not merged with the
*nativus* branch merely because *national* has the familiar spelling.


### Stage binding omission found and fixed

Nine earlier records with reviewed first-formative evidence had no
canonical key. The model competition join therefore skipped the entries
even where their corpus frequency was already verified. The scoped
reconciliation returns eight of those entries to experimental competition
with explicit model keys and the earlier authority unchanged. This
includes *incertain*, *soliste*, and *nombreux*, without recalculating or
reallocating their original frequency data. The exact *serveur* reading
has documentary evidence but lacks compatible accepted membership;
it is neither reinstated nor counted for ranking. Missing keys now
emit an explicit blocker rather than a silently skipped comparison.


### Public TLFi exact-head evidence for French roots

The official public [TLFi entries](https://www.atilf.fr/ressources/tlfi/)
returned 57 exact word-and-part-of-speech histories among the sixty
priority articles. This did not use the institution-gated bulk XML.
Ten readings were then separately matched with the earliest formative
event, using Latin dictionary anchors where appropriate. *Construire*
and *construction* retain one older *con-* branch although they have
distinct lexical frequencies. *Fait* is the noun, not every inflected
use of *faire*. Corpus sources and labels were reconciled independently;
no new normative decision or corpus estimate of an individual sense
was created.


A subsequent sweep of the remaining compact German article inventory
read all 424 distinct locator routes. 421 returned explicitly named
matching heads and three yielded broader or nonmatching pages. This is
coverage of documentary lookup, not assignment of those 421 models.


The complete German article pass was also split into exact editorial
head paragraphs to avoid assigning a neighbouring head's origin to the
requested lexeme. 420 unique paragraphs could be independently matched;
65 Latin parent cues survive the strict classical lookup, before manual
identity/formation validation. Twelve further scoped chains passed
both checks and were separately matched to dlexDB typed evidence.
Four of those are later forms of already documented models, including
*perfekt/Perfektion* and *national/Nation*. *Segmentum* is explicitly
recorded as later than *segmen*, so German *Segment* is not assigned
a first model from its final spelling.


### Complete Vasmer source and exact Russian model/frequency review

The author-supplied complete digitized Vasmer edition contains 18,279
articles. The 1,102 numbered records of the earlier working catalogue
remain traceable. Exact modern spelling matched 128 admitted unbound
Russian derivative scopes, of which 122 had not been carried with an
exact head in that catalogue. An exact spelling match is not a
derivational classification. Ten separate exact linguistic readings
were then corroborated by Vasmer's documented donor and classical
source anchors. *Нация* and *национальный* share the earlier *natio*
formation, whereas *информация* retains the independent prefix from
*informare*, before the later noun ending.

Seventeen genuine typed source lanes supply positive bounds for the
ten Russian scopes. For *процесс* and *проект*, the approved RuWaC
source rows do not exactly reconcile, so no positive RuWaC amount is
assigned. For *национальный*, the older RNC merged adjective/adverb
bin is held; its separately reconciled RuWaC adjective data is used.
No corpus count is attributed to an individual meaning. The source ZIP
and article prose are not redistributed.


Two additional Russian models have one observed leading archived scope,
but no verified external comparison yet. They now receive an explicit
missing-outside-evidence state, rather than being conflated with models
whose known external candidates have documented weaker bounds.


The targeted Russian outside screen reads the complete pinned
443,260-record lexical export and all three approved frequency files,
with separate literal word forms and deliberately overinclusive
orthographic envelopes. The clear [Грамота derivation
source](https://gramota.ru/poisk?mode=all&query=%D0%B8%D0%BD%D1%84%D0%BE%D1%80%D0%BC%D0%B0%D1%86%D0%B8%D0%B5%D0%B9)
covers *информационный* and *информативный*. Both strict spelling
upper bounds fall below the independently verified *информация*
floor. Three more named dictionary routes are strictly weaker within
these two observed model horizons. Unresolved surface cues, including
possible compounds and inflectional/OCR shapes, are kept in a
separate triage set. They do not assert eligibility or prove a complete
outside candidate inventory.


### Russian subtitle transformation recovered for exact scope comparisons

Replaying the original Russian 2018 wordform source with the pinned
OpenCorpora/Pymorphy constructor reproduces 496,964 of 496,976
approved lemma frequencies when each wordform's six-decimal IPM is
rounded before aggregating it into the lemma. The alternative
post-aggregation rounding only matches 426,851. Retained mass is
152,944,432 tokens. The twelve residual spellings are reported
separately and exclude both nominated nouns.

Each named lemma exactly follows the recovered source pipeline. Only
one non-ambiguous instrumental form is allocated to each whole noun:
1,886 original *информацией* and 866 *моделью* occurrences. The
separate history and corpus checks yield conservative category-blended
F lower bounds of 81.794655 and 74.005440. These improve the outside
comparison without allocating a particular semantic sense or claiming
full equivalence for the twelve leftover source spellings.


### Treccani primary Italian entries and exact corpus separation

Sixty-five priority [Treccani vocabulary](https://www.treccani.it/vocabolario/)
requests returned fifty exact current entries, three ambiguous headings,
and twelve unavailable or nonmatching exact routes. Fourteen exact model
histories were then independently verified. For instance, *ritenere*,
*ottenere*, *contenere* and *sostenere* keep four documented historical
prefixes on the holding root rather than being one group defined by
their shared ending.

Eight verb readings and two noun readings have separately reconciled
frequency evidence from Morph-it, two native lexical editions and the
original approved itWaC unigram. Four additional cases have retained
proof of their model without taking an undifferentiated spelling
count: *struttura*, *processo*, *modello* and *nazionale* have another
word or part of speech in the literal-form inventory.


### Expanded French TLFi historical dependencies and Italian recovery through forms

The French 180-route pass returned 175 exact single history sections.
Thirty-six contained explicit native or classical dependency cues.
Nineteen exact readings were further checked with their documented
earliest branches and separate original corpus observations. In
particular, *véritable* keeps the earlier *vérité* formation before
its own later *-able*; *position*, *proposition*, *disposition*,
*exposition* and *opposition* do not share a model just because the
modern nouns end alike.

Both original uncleaned Italian subtitle editions were then replayed
exactly for the held spelling cases. The archived noun *struttura*
was independently recovered because the only contributory form,
*strutture*, is exclusively the relevant plural noun in original
Morph-it. The source counts are 891 and 1,149, yielding 4.786580
and 4.758865 IPM. The directly observed web spelling continues as an
upper bound only and was not reallocated. At this checkpoint *processo*,
*modello* and *nazionale* remain held for the distinct forms/heads.


### Full exact TLFi lookup coverage and Italian context allocation

The French open-public archive route reaches 997 word/POS page keys.
920 yield one exact history, 60 lack a unique history, and 17 public
routes did not respond. 221 of the exact histories provide native/base
or independently linked Latin cues for further analysis. Three French
native base-and-suffix cases now bind unambiguously: *portage*,
*ferreux* and *ferrite*. The competing histories of *format* and
*tendon* remain separate; the first visible suffix statement is not
enough when the article explicitly retains a different historical path.

All 55,829 original Italian 2018 first-film XML routes were replayed
with checksums; all 18 independent spelling controls matched. Only
case-preserved adjacent grammatical contexts inside the original
token sequence were accepted, and only if their forms enter the
approved lookup preimage. Those confirm lower bounds from 479 plural
*processi* noun contexts, 668 plural *modelli* noun contexts, and 768
*postnominal adjective* contexts for *nazionale/nazionali*. The
homographic alternate usages are not assigned a lexical total.

### English historical source and full BNC comparison

The fixed GNU GCIDE 0.54 release has 131,563 exact entry blocks across
all 26 files. With the previously documented 42 English archive scopes
excluded from the discovery set, 1,312 active English scopes have a
literal historical entry and 92 do not. 258 distinct headwords have a
parent cue independently recoverable from Lewis & Short. These offers
are deliberately not assignments. 20 exact first historical formation
scopes were then bound to 19 model keys, including the single earlier
Latin prefix model for *extension* and *extensive*. The checked *model*
and *structure* verbal scopes were not bound from the noun-only source.
This yields 280 attested first-formation scopes and 224 distinct
documented model keys in the updated archive.

All 4,049 deposited BNC XML documents were scanned again. Fifteen of
these twenty target spellings reproduce the approved normalized
numeric frequency, but none preserve the independent XML per-form
contributor frequencies exactly. Raw counts and tagged frequencies
are retained separately; no new lexical IPM is claimed from that
experiment. Approved spelling profiles, coverage, independent
arithmetic and the remaining model-pool and quality gates are
reported separately. No production assignment or frozen membership
decision has changed.

The next exact-pivot pass adds eleven English archive scopes, for 291
documented first formations and 229 model keys overall. The Latin
pivot sameness check now fails the build if the earliest component
diverges for the exact same family and classical pivot, even across
borrowing languages. For example, *natural* inherits the established
*-tura* of *nature*; *national* belongs to the distinct *natio* model.
*Modulate/modulation*, *alternate/alternation* and *sonorous/sonority*
share their respective earlier lexical pivots. *Saline* was not
attached to the distinct Latin noun *salinae* just because that noun
appears in a source with related words. *Auditory* remains reserved
for an explicit determination of its first formation.

### Recursive dictionary search and BNC document-level lower bounds

Reverse lookup now follows transitive explicit dictionary routes in all
six byte-pinned editions, through all reachable annotated nodes. A
Latin orthographic comparison alias admits leads (never normative
memberships), but exact donor tokens and source line digests are kept.
Direct and transitive output unite in 597 model/word/POS routes, 146
not observed in the one-step search. All 23 approved frequency
sources bound the 524 nonarchival candidate routes. Routes without a
readable source or with incomplete etymological annotations prevent
asserting general completeness beyond this finite explicit graph.

In the deposited BNC, pair matches require independent control
fingerprints rather than similar document length. 3,270 of 4,049 had
unique control fingerprints; 674 agreed for every present control.
None had an identical unprocessed word multiset. A documented four-word
legacy metadata quarantine (amp, apos, doc, quot; none a target) then
gave 42 document pairs matching every remaining lexical word count.
Only these aligned documents and exact approved preimage spellings
supply positive noun/adjective lower bounds for six specified English
lexemes. Some floors are very small. The remaining corpus and individual
senses are unallocated. The 196 archival lexical-F intervals were
verified against the independent Decimal implementation, with no
numeric discrepancies.

### Expanded historical and original tagged-corpus evidence

The complete public University of Barcelona DiCCA-XV neologism
index contains 348 pages and 6,958 distinct editorial entries. 191
exact archived Spanish word headings have historical witnesses.
42 unique current archived Spanish readings can be tied to named
original derivations and previously verified classical first pivots.
Forty-two standalone lexeme/POS scopes also reconcile to original
CORPES and the approved source bytes, without claiming sense IPM.

GCIDE and Lewis & Short separately support an additional 50 exact
English archival chains (81 from this route in total). Two mismatched
archival parts of speech did not pass the transfer gate. The direct
Pfeifer route adds 24 confirmed German historical chains (36 from
this specific route). 29 German original dlexDB case/POS profiles
were also bound to unique current lexical heads; seven unmatched or
ambiguous heads did not receive frequencies. The German clean-up is
case-only for the approved spelling, and retains exact case in the
original tagged corpus locators. It does not allocate frequencies
by a diacritic-insensitive guess.

The assembled ledger has 407 attested first formations, 336 working
model keys, and 256 independently recomputed lexical-F intervals
with no arithmetic mismatch. 691 observed documentary discovery
routes and 606 external spelling bounds are retained. These are
not finite proof of the complete live candidate inventory; 6.4.3
does not claim globally certified representatives.

### Italian scope alignment and explicit Latin reverse ancestry

The fixed Italian article tranche has 518 source attempts already
cached, of which 476 have an exact current head and extractable
etymological introduction. It supports 55 exact archive chains;
44 original itWaC lexical scopes also pass Morph-it and both modern
lexical inspections, and 11 were held. Four further established
Italian archive readings in the constriction/restriction family
receive separate prefix models, retaining two earlier owner-approved
memberships as-is.

The previous explicit reverse search did not index the Latin
ancestor from models keyed by an independent prefix. Those seeds
now carry original entry locators and hash comparisons, and the
search follows strict original Latin child-to-parent entries as
candidate discovery only. The six finite editions yield 939 distinct
routes (338 beyond a one-step pass), with 793 outside frequency
envelopes and 144 strict exclusions. *Costrittivo* is real and in
scope for comparison, but original exact spelling bounds in the
three approved sources give F≤3.451870 versus *costringere*
F≥40.658304. Independent dictionary evidence puts *ricostringere* in
the separate repetition-*ri-* model. No global model horizon is
certified, no normative membership is newly assigned; a finite
annotated source graph is not the complete real-world lexicon.

Current assembled evidence: 466 exact first historical formation
scopes, 378 working model keys and 300 independently verified
lexical frequency intervals. Seven models have a strictly ordered
observed frontier, but the complete candidate set remains unproven.

### Full Italian route attempt, additional Vasmer families and BNC scopes

Treccani was queried for all 984 distinct unresolved current Italian
archive headings in the fixed intake order. 818 return an exact
publisher head, 28 return an unsuitable/ambiguous head and 138 were
not retrieved; no absence is treated as lexical disproof. Across
old and new cached matched heads, 807 exact etymological introductions
are documented. The independently reviewed expanded set now includes
94 Italian chains (39 more than the prior tranche, including serial
*nazionale → nazionalista*) and 76 exact original itWaC lexical POS
profiles. Eighteen remain held at the morphological/reading gate.

Thirty-five additional accepted Russian archival scopes were bound to
explicit Vasmer history and independently verified classical loci.
34 additional Russian lexemes got positive original scoped RNC/RuWaC
observations (44 total using this specific route, 80 individual raw
source lanes). Nine spelling/POS/source observations were held,
including *рекреация* with no unique independently confirmed current
head in the pinned lexical source. *Процесс/процессия* share *pro-*;
*конструкция/инструкция* preserve distinct earlier independent
prefixes. The original 42 fully aligned BNC documents also establish
18 further English lexical frequency floors on the expanded
historical scopes. No frequency is assigned to an independent sense.

The 540 exact first formations map to 436 working keys. The frozen
Decimal implementation confirmed all 384 lexical intervals without
disagreement. The recursive documentary graph supplies 986 candidate
routes and 829 nonarchival spelling envelopes; 160 of the latter
are strictly noncompetitive in their observed working scope.
No covered source or independent evaluation is redefined as proof
of complete global candidate inventory.

### French named historical pivots and exclusive open-work census

The full TLFi article evidence and the independently pinned Latin
clauses establish the first substantive formation in 51 further
French archival readings. In later national/structure continuations,
the earliest historically established model is retained rather than
creating an independent model for every late suffix. The independent
current lexical head matches the original approved POS stratum in
51 cases: 50 Lexique books observations and 51 original Wikipedia
observations, with no allocation of a time-era or individual sense.

The first-blocker census accounts for all 4,362 archived groups
and all 8,224 archived active members without double-counting an
exclusive category. 3,193 groups still have admissible members
lacking evidence of first formation. 982 have no currently
admissible exact archived member; 55 first lack lexical frequency
evidence; 125 have fully documented eligible *archival* scopes but
no certified complete wider candidate inventory; and seven old
archive groups are empty. None of the categories implies missing
wordforms or frequencies equal zero, or a passed independent test.

The build now has 591 attested first formations, 479 working keys,
435 independently checked lexical frequency intervals, 1,137
explicit candidate routes, and 954 external spelling evidence
envelopes, of which 200 are already strictly noncompetitive within
their documented windows. The experimental representative output
is not promoted to a completely scoped production assignment.

### Cross-language earliest branches and the F→P boundary

Original dictionary clause roles now have an explicit check:
a borrowed comparator is not the named etymological parent.
The exact French *émotion* reading is attested through *émouvoir*
and Latin e-/ex-movere. The historical comparison to *motion*
does not move it into the unprefixed *motio* model. More generally,
parallel headword sections and incidental comparatives are kept
outside the automatic definitive path. For German *Modell*, the
primary Pfeifer paragraph independently establishes the
*modus → modulus → modellus → modello* route; the later German
borrowing does not create a new lexical model.

52 more exact archival formations were bound (38 Italian, 8
French, 6 German). 40 additional original corpus lemma/POS
profiles were verified (27 Italian, 8 French, 5 German). The working
totals are 643 exact formative scopes, 516 working model keys, and
475 independently recomputed lexical frequency intervals. 1,246
documentary routes, 1,043 nonarchival frequency envelopes, and
217 strict noncompetitive bounds are retained without universal
coverage or new normative assignments.

The JavaScript two-stage selection was separately compared against
the frozen Decimal arithmetic across 256 deterministic interval
fixtures (roots and affixes, open and closed). The representative
filter uses F first; root P then uses A only on eligible alternatives.
Affixes are ordered by F and their distinct model leaders are summed
within each source before scoring. Existing root/affix point
fixtures, a source-wise affix sum and strict safe early-pruning
controls all match. These are arithmetic and conformance tests,
not an independently adjudicated linguistic release evaluation.

### Spanish expansion and protection of the earlier comparison partition

The exact DiCCA/CORPES join now documents 68 Spanish chains and 67
original lexical frequencies. 26 historical scopes and 25 positive
typed profiles were added since the preceding tranche; one current
same-POS lexical identity was not uniquely resolved. The full working
snapshot comprises 669 attested first formations, 537 working model
keys and 500 verified exact lexical-frequency intervals. The broader
candidate graph has 1,253 explicit routes and 1,047 outside spelling
bounds. It remains an evidence graph, not a membership release.

The 180-family prior Word registry is a source for recovery, not
independent scoring labels. At 374 same-family, same-language,
uniquely matching displayed words with documented present models, no
two old displayed words collapsed into the same proven current key.
This says nothing about as-yet-undocumented words or independent
scientific quality.

The scope census now distinguishes missing evidence from records
that possess older cited reading evidence but were not included in
the current working intake. 1,437 older derivative entries with
cited exact head/POS/gloss belong to the frozen internal-validation
partition; they were not copied into development and neither the
prior membership status nor any scientific test was changed. Only
aggregate receipt counts are published, not rows of the held
comparison set. The independent scientific review is still not
available and the wider model candidate inventories are not closed.

### Archive label recovery and English/German original token witnesses

All 76 eligible development-only records with cited historical
reading evidence and a renamed family now have an unambiguous
current routing suggestion. Thirteen named Romance verbs were
examined against exact publisher clauses and independently pinned
Latin prefix loci; 10 have both documentary links. None were
activated, ranked, or copied from the reserved evaluation strata.
Restored family labels are not admissibility decisions.

The historical lookup intermediates for English 2016, English 2018
and German 2018 are byte-identical to their original published
artifacts. Their respective denominators are 534,751,689;
690,871,569; and 155,349,177. Three full audits were added to the
five previously reproduced intermediates. These are counts tied
to an exact original spelling transformation, not automatic
lexical-head or individual sense counts.

For 34 English scopes explicitly selected from the frozen prior
frequency frontier, four positive BNC word/POS lower bounds
were verified in the independently matched document subset:
audition (1), finalize (1), formal (4), temporary (9). The exact
archived gloss also matches a unique modern lexical head in
that POS. Eight scopes lack agreement with locked whole spelling
count and 22 lack positive in-scope tokens in the exact subset;
none were filled with estimated counts. There are now 504
documented lexical F intervals and no independent arithmetic
discrepancies. 56 archival pools first require frequency proof;
150 have complete evidence for their currently documented archival
members only. The global horizon and independent review remain open.

### Explicit French parent histories and later suffixes

Fourteen previously unbound French lexical parents now have exact
TLFi historical routes and independent classical entry locators.
Eighteen exact lexical derivatives retain their earliest parent's
model instead of introducing a model for a later French suffix.
For example, both *transporter* and *transporteur* retain trans-
attested in *transportare*. The later -eur is preserved as a
separate morphological operation only. *Séquentiel* and
*conséquemment* do not merge: their distinct first operations are
retained. This adds 32 working chains, bringing the total to 701
across 550 model keys.

Thirty exact originally approved lexical frequency profiles
were bound from the Lexique books and French Wikipedia lists
(28 and 30 source-specific observations, respectively); two
unresolved or nonunique modern category heads remain held.
There are 534 independently recomputed lexical F intervals.
No normative entries, individual sense frequencies, source
weights, or production files changed.

The revised six-dictionary search has 1,324 explicit candidate
routes and 1,095 outside spelling upper/lower envelopes. The
earlier registry comparison now aligns 387 exact displayed
readings, with no false equivalence implied by that diagnostic.
First documented formation is still missing in 3,161 archival
groups; 156 have evidence for their currently admitted archive
members but no closed external inventory.

### Literal Latin donor versus a mere English dictionary comparison

The pinned GCIDE edition was reopened at 262 exact etymology
entries. The early-formation supplement retains 54 independently
validated English lexical chains (53 model keys); the portable
donor filter vetoes comparison-only cases such as *requisition*
in that edition. The explicitly marked Latin variant *diruptio*
in the same donor phrase as *disruptio* is verified separately.
No decision is imputed for *auditory*. Three additional BNC
word/POS lower bounds were verified within the same 42 exact
documents (conversation: 23, formation: 2, intersection: 1);
none is a complete sense-specific count.

The cross-language reverse graph now propagates original English
prefix witnesses and explicit French source-linked parent
witnesses, while new lexical relationships remain discovery
candidates until tied to exact admissible scope. There are 755
documented first-formative scopes, 601 working models, 537
independently recomputed lexical F intervals, 1,419 documentary
routes and 1,160 outside spelling envelopes. The current archival
gate leaves 3,144 groups first missing a documentary formative
chain, 72 first missing scoped frequency, 982 without an admitted
reading and 7 empty. The 157 groups with documented current
archived members remain open beyond that bounded archive.

### The original books source distinguishes omitted printed rows from missing evidence

A monotonic sensitivity calculation identifies 624 observed
frequency-comparison questions. In 117 of them, sufficient new
information from one specific category alone can establish
noncompetition; the reported cap is a proof target, not an imputed
frequency. The remaining search is still an open frontier.

Reading all 142,694 rows of the pinned Lexique 3.83 edition
recovered original literal book-lemma witnesses for 39 previously
unbounded spelling-scope routes. In the source these are decimal
0.00 rows, not missing entries. The approved check uses the more
permissive 0.01 upper bound per distinct visible spelling and POS,
does not change the approved lists and does not make a sense-level
frequency claim. Eighteen observed outside challenger routes now
fall strictly below a known model floor, bringing the frozen
spelling-route measure from 234 to 252. For example, the source
caps *émotionnellement* below the already documented lexical
floor for *émotion*. Cases lacking an exact original row remain open.

The original three French/Italian historical subtitle lookup
intermediates were also reproduced exactly over every current
outside spelling candidate in those languages. Non-observation
there was not used as a numeric zero. All 5,182,078 French and
4,724,603 Italian original WaCky lemma rows were audited separately
(119,651 and 115,937 original approved count controls, respectively).
146 of 177 currently unsupported exact spelling heads have positive
raw records; the data and exact locus are retained for subsequent
lemma-alias and case review, not treated as POS or sense evidence.

### Observed wordform buckets are not competing lexical heads

A source-labelled language bridge now explicitly checks whether
the English GCIDE Latin source and a previously proven family's
first formative can be linked by strict historical edges.
It surfaced five unbound working cases; four passed exact review
(civility, inquisition, tenacity, vacuous). Contemporary is held
because the dictionary also names an independent prefix; the
single adduced base cannot settle the full formative order. The
working model stage now has 759 first-formative scopes, 605
model keys, 537 independently calculated F intervals, 1,448
explicit documented routes and 1,181 outside spelling envelopes.

For 147 outside model and POS routes, independent modern wordform
locations were joined to positive unigrams from the original
French and Italian WaCky editions. Twenty-eight would fall below
the current F floor if that attested spelling preimage were proven
complete. No unseen spelling or token was assumed absent, no
individual sense or lexical IPM was assigned, and these
conditional calculations are not final eliminations.

A separate rule tests the exact Italian lexical head metadata for
an attached grammatical pronoun. Nine of 67 outside verbal routes
were proved to be grammatical forms rather than lexical
derivatives; five have exact Morph-it evidence as well. For
example, *informarlo* and *informarle* are verbal forms of
*informare*. Other POS readings, all historical source counts
and established memberships are preserved. This removes those
verbal readings from model competition only, not from the search
ledger or the source corpora.

### Expanded literal original French donor formulations

The TLFi audit now distinguishes explicitly worded inherited,
borrowed and Latin source cases including the previously missed
lower/late/Christian Latin formulations. Of 48 newly identified
candidate links to already independently established oldest
family branches, 47 direct documentary histories were validated.
One case remains explicitly open: for *intersection* the TLFi
states *inter* plus *sectio*, while a classical chain gives
*interseco* as the immediate origin. Merely finding a shared
lexical ancestor is not used to resolve the first substantive
operation.

The approved original French sources provided 46 typed lemma
intervals, with one competing or missing modern POS held open.
Retained totals: 806 historical chains, 643 working models, 583
frequency intervals, 1,528 explicit candidate routes and 1,244
outside spelling envelopes. The strict outside spelling-route
measure is now 272 (252 ordinary spelling envelopes and 20
original book-literal refinements). The French *constriction*
branch now has an explicit potentially competitive older
*contraindre* route, so it is not treated as a closed candidate
inventory. 3,124 old groups still first lack documentation of a
formative element, and no independent linguistic release metrics
have been certified.

### Document-specific BNC wordform matches and reused model discovery

Within 674 uniquely identified documents whose two independent
control groups exactly match the old BNC count ledger, each
targeted contemporary Oxford XML POS observation was accepted
only when its exact literal wordform count separately matched
the corresponding original document ledger row. All accepted
form counts also fit the full original contributor aggregate
for their approved lemma. A unique exact dictionary head/POS
and the actual earlier lexical gloss were required. From 161
eligible archive scopes, 78 positive lower bounds passed:
57 new experimental lexical F intervals and 20 stronger prior
lower bounds (one retained unchanged). Examples are 585
confirmed natural adjective tokens and 473 conversation noun
tokens; these are deliberately lower bounds, not individual
sense counts or inferred absences.

A frequency-only replay proved the unchanged topology of 805
documented stable lexical model seeds and retained exactly
1,528 documentary routes and 1,244 external spelling envelopes.
It updated only the relative decision of three observed external
routes without redoing or reclassifying historical membership.
Original source values and all first-formation proofs were
preserved. The independent numeric oracle now reproduces all
640 archived lexical F intervals. Fifty-five archival groups
first lack scoped frequency, 194 have evidence for their shown
archive members but no closed external inventory, and 3,124
first lack an established historical formation.

The French constringere search records six current named
possibilities. Two old development-only words share the history
and have strict experimental lexical book lower bounds above
the documented incumbent upper bound: contraindre (F≥18.9684)
and contrainte (F≥11.2046), against constriction F≤4.2881.
The first two remain pending admissibility, so no leader is
appointed or removed. The prior owner registry independently
displays 36/76 exact older alias spellings, including contrainte;
this is preserved evidence, not a new current approval by
spelling or an independent scientific dataset.

### Earlier typed lexical frequency frontiers in four languages

Ten remaining French, Spanish and German scopes were bound to
reconciled tags from the exact original Lexique/LeXiK, CORPES
and dlexDB releases. The German lowercase projection was not
copied to different case words automatically: the original tag
ledger certifies the exact case and category, and matching
publisher definitions independently support *Regression* and
*Kontribution*. German *Attraktion* and *Extension* remain open
rather than conflating alternate lexical readings.

The official Italian 2018 subtitle release was independently
reopened across the same 55,829 CRC-verified unique films and
its original published lookup reconstructed byte-for-byte.
Five positive Italian noun lexical intervals were bounded using
literal forms with independent noun-only morphological typing.
For *scrittura*, the singular spelling has a genuine verb
homograph; the proof uses only 161 strict contexts of the pure
nominal plural *scritture*. Four other exact readings obtained
positive lower bounds; unrelated or missing corpus observations
were not assigned zero.

One additional observed competitor falls strictly below its
incumbent from the frequency update. There are 655 independently
recomputed archived frequency intervals across 806 historical
scopes; the model topology remains unchanged. The first remaining
question is frequency for 41 old groups. The normative index,
earlier owner decisions, formulas and production remain unchanged.

### The original classical participle annotation and remaining test gate

The Lewis & Short XML was reread at the head-grammar level, not
just the generic etymology subdivision. The audit recovered
678 unique noun/verb-head grammatical pointers, requiring a
participle marker and an explicit from/see citation to a single
parent verb. Twelve previously unbound exact national readers
can now be linked to independently corroborated first root
prefixes through this documentary pointer. For example, the
English *erect* inherits ex- through *erigo*, while the explicitly
marked Latin participle is not another independent earliest model.
The connected folder remains research-only and no membership
or prior owner verdict changes.

The independently linked BNC document × wordform proof adds
seven original lexical lower bounds in this tranche, including
*contribute* (240), *convenient* (123), and *emotion* (66). The
available evidence comprises 818 first-formative identities,
647 working model keys, 662 independently recalculated
archival lexical frequencies, 1,549 documentary routes and
1,259 outside spelling envelopes. Seven finite observed winner
comparisons remain separate from global completeness and from
two still-open comparisons with known outside leads.

For Spanish *audiencia*, a historically recorded *audienciero*
was identified in the 1869 Academy edition. Its modern ordinary
eligibility and source frequencies are not certified, so its
historical relevance is retained in competition diagnostics
without voting it into the normative index.

Only metadata from the independent review package was checked.
It contains 2,569 candidate spellings in 28 internal validation
families, zero completed independent reviews, and a blank
answer template. No candidate rows, answer forms, or evaluation
labels were opened to perform this check. This package does not
constitute a finished population estimate or independent closed
test, and the frozen external gate is still not authorized.

### Replayed historical prefixes and source roles (checkpoints 60–61)

- Six languages: 16 exact archived uses returned to documented classical prefix paths. Original corpus evidence adds 13 lexical intervals: five FR/ES/DE, four IT, two RU, and two BNC. No added memberships.
- Reviewed all 51 earlier French classical-source roles. In the archived carrying sense, *portable* is a French derivative of *porter* in *-able* (TLFi and Académie); the Latin influence does not establish the earlier Latin tolerance branch for that reading. The original spelling frequency is untouched; it cannot be allocated across the conflated lexical histories, so only this exact research interval is suspended. This is a first-component correction, not an exclusion.
- Added 53 later derivatives whose inherited first component was independently established, including six French intermediate links corrected by the original publisher. Three donor/reading ambiguities remain withheld. Added 17 French typed lexical intervals, 12 BNC documented-PoS floors, and five original Italian subtitle predicate floors from 55,829 CRC-verified titles. No sense-specific IPM assigned.
- Deterministic archival replay: 887 scoped first formations in 658 working model keys; 708 lexical intervals, independently recomputed with zero numeric mismatches; 1,559 documented routes and 1,270 externally observed spelling envelopes. Seven highest candidates in their finite observed horizons, two of nine archive-unique cases still have outside challengers, none certified globally.
- Of 4,362 archival groups, 3,100 first require documentary formation evidence and 52 first require unresolved lexical frequency; these categories are disjoint and descriptive, not accuracy statistics. Formal independent acceptance remains open; frozen production and approved source numbers unchanged. The local and exact branch tests are evidence of reproducibility, not a substitute for independently ruled validation.

### Exact later derivatives and independent root prefixes (checkpoint 62)

- Second native derivation review confirmed *pédalage*, *localización* in the finding sense, and psychological *mentalistic*. Held the Spanish localization-professional *localizador*: the academic dictionary's modern ticket and filming-location senses do not validate the archived technical derivation.
- Of 32 exact archived prefix hypotheses, 11 histories validated against primary editorial evidence. The later Italian *ricostruzione* inherits the independent iterative prefix in *ricostruire*. The documented less-common spelling *redistribuzione* does not count as an additional lexeme or model before lexical-identity reconciliation.
- A fixed 45-head follow-up recovered two exact positive BNC lower counts (*sanitary* 16, *sanity* 7). No evidence was forced when source identity, part of speech, attested count, or archived scope could not be reproduced.
- Rerun: 901 named archival formations, 668 experimental keys, 710 independently checked lexical intervals, 1,563 documentary routes, 1,273 external spelling envelopes. First unresolved formation blockers fell from 3,100 to 3,096; the exclusive frequency-only category consequently covers 56, not 52. Both are open-work counts, not accuracy or gold labels. Seven archival winners still have only a finite observed horizon, two have surviving outside challengers, and no global representatives are certified.

### Meaning-specific classical and Italian lexical checks (checkpoint 63)

- Seven exact French readings now link the primary historical entry to a separate classical ancestry proof: *déportation*, *injection*, *affluence*, *spectre* as an apparition, *nutriment*, *stabilité* and *crédulité*. For *stabilité*, later *-itas* inherits the earlier *-bilis* model. For *injection*, the medical reading continues a documented lower-Latin use rather than a spelling-only match.
- All seven now have a lexical frequency interval from the original French books and/or Wikipedia sources. The older frequency-only Italian cohort added *fratturare* (unique verb in the original itWaC unigram, Morph-it and both lexical editions); 13 Italian scopes were left unallocated. No individual sense IPM asserted.
- Replayed 908 scoped first formations, 675 working keys and 718 independently verified frequency intervals, 1,578 routes and 1,285 externally observed spelling envelopes. Earliest-formation blockers: 3,095; frequency-only blockers: 56; all archival scopes documented but global competitor horizon incomplete: 222. Seven provisional finite-horizon leaders and two external-open cases are not final selection. Independent validation still has no usable scored sample. No production or archival membership changed.

### Disjoint BNC document evidence and classical homographs (checkpoint 64)

- Against two prior BNC control cohorts, a third disjoint cohort corroborated 2,234 more one-to-one legacy/XML document joins. The new cohort requires at least 20 exact nonzero counts, >=90% control agreement and a margin of >=10 over the strongest competing legacy document. Link proof alone never counts a target token. Its original historical wordform contributor, document-local count, exact tagged lemma/POS and archived lexical entry must separately agree.
- In the two exact English cohorts, 96 lexical sources have positive lower bounds (+16 newly recoverable and +80 stronger original source bounds). The observed minimum for *sanitary* goes from 16 to 204; no sense distribution is inferred. Independent arithmetic recomputed all 734 archival lexical intervals without discrepancies.
- Three exact root-prefix histories were added. The TLFi French negative *inhabitable* leads to the attested Latin negative homograph, not the separate positive form in some classical dictionaries. The other cases are French *réaction* and Italian *compassione*. No change to normative memberships.
- Replayed 911 documentary chain scopes, 678 experimental keys, 1,593 routes, 1,298 outside spelling envelopes. Frequency-only first blockers declined from 56 to 49; previously unidentified formation fell from 3,095 to 3,094, while external inventory remains unclosed in 230 archived groups with documented evidence. Seven finite observed winners and two external-open candidates are provisional only; global certified representatives remain zero. This work changed no approved lists or production deployment.

### Numbered historical references and a shared Latin branch (checkpoint 65)

- Eight exact English, Italian and French readings now retain the older ancestor named in numbered Lewis & Short subentries. A later suffix is not a distinct root model when the older etymon is documented: for example *stationary* and *stazionario* follow *statio*, and *suspension* retains the historically separate *sub-* on *pendere*.
- Nine exact modern scopes in the *concedere* lineage are documented, including eight newly modeled scopes. The exact older Italian *concedere* was re-keyed in the experimental index because the pinned classical article describes it as strengthened *cedere*. The old key is logged; original typed frequency, exact lexical identity, and membership are preserved.
- Recovered 11 more lexical frequency intervals (three independently tagged BNC floors for numbered histories, two French and one Italian exact earlier prefix profiles, five original tagged German/Spanish/French profiles for the *concedere* lineage). No sense-IPM allocation and zero independent arithmetic mismatches.
- Replayed now: 927 named first formations, 688 working model keys, 745 lexical frequency intervals, 1,610 documentary routes and 1,313 outside spelling envelopes. First formation blockers 3,085, frequency-only 52, globally unclosed after known archival evidence 236, no admitted archival scope 982, empty 7. Eleven fresh intervals and better formation evidence do not remove a global candidate-pool or independent validation requirement.

### Shared classical donor branches across current recipients (checkpoint 66)

- Verified 22 exact archived histories in five languages from five separately documented ancestral paths: *evenire*, *statio*, *temporalis*, *credulus*, and *suspendo*. An inherited model does not imply a borrowed frequency. The German chemical *Suspension* is still held because the cited historical clause alone does not verify that exact reading.
- Recovered 18 original lexical intervals: four French, five Italian, seven Spanish and two German. The Italian *temporale* adjective is distinct from the weather noun, and the mixed word-level total was not assigned. Neither of two English newly attached readings met the original corpus binding gate; neither was zero-filled.
- Reproduced 949 first formations, 698 work keys, 763 lexical intervals, 1,613 routes and 1,319 external spelling envelopes. First formation blockers decreased to 3,072; 56 groups now first need exact frequency data and 245 documented groups still lack a complete candidate horizon. The comparative validation packet remains unscored and is not an independent gold sample.

### Six-language contact / contagion lineage (checkpoint 67)

- Fifteen exact lexical readings in six languages identify *contactus*, *contagio* and *contagiosus* as distinct historical intermediates, all under the touching *contingere* root's independent *con-* in this family. The separate Latin wetting homograph is explicitly excluded as a formative witness. Unproven modern or specialized donor routes were not promoted.
- Original typed corpus evidence attached 12 new lexical frequency intervals: three French, one Italian, three Spanish, one German, one Russian and three English. Missing Italian lexical or POS distinctions were left open. No sense-specific IPM allocation.
- Replayed 964 first formations, 704 working keys, 775 lexical intervals, 1,632 documentary routes and 1,337 outside spelling envelopes. First formation blockers now 3,069; 57 frequency-only, 247 open global horizons after documented archival scopes, 982 no currently admitted archival scope, seven empty. Formal validation remains open, and production is untouched.

### Scoped scribo routes and reusable exact dictionary graph (checkpoint 68)

- Added 12 source-backed current readings from the independent *prae-*, *in-* and *trans-* Latin formations on *scribo*, across all six control languages. Retained the existing owner-working authority on the one Italian scope. No English constructed-script *conscript* matched to a military enrollment branch; no Italian inflection-only *prescritto* promoted as a model.
- Attached nine original lexical intervals (FR one, IT one, DE/ES four, RU two, BNC one). Original typed contributors and identity gates are unchanged; an unlinked or unavailable source contributes no invented observation.
- A source-hash keyed adjacency cache (not a model or membership cache) retains all 433,495 explicit edges read from 4,156,600 original dictionary rows. With the same diagnostic seed, the indexed transitive replay's 1,522 candidate paths and the direct replay's 939 candidate paths matched their uncached byte digests. The transitive pass measured 79 s including first cache creation and 6 s warm; the direct cache replay measured 25.2 s including preparing the archive maps. These are individual pass timings, not end-to-end build times. Incomplete, corrupt, or stale cache entries are not authoritative.
- Working replay: 976 first formations, 712 research keys, 784 lexical intervals, 1,635 documentary routes and 1,341 external spelling envelopes. First-formation blockers 3,061; frequency-only 59; global inventory incomplete after archival documentary resolution 253. The independent scientific validation sample has not been provided, and no representative is claimed globally final.

### Exact cross-recipient pivots and lexical non-regression (checkpoint 69)

- Ten archived readings reuse an explicitly named earlier Latin pivot independently corroborated for the exact recipient reading. *Structure* is the English verb in this check, not the noun. *Auditory* and German *Flexibilität* remain withheld at their unresolved historical source roles.
- Seven new typed corpus intervals: one French, four German/Spanish, one Russian, one BNC. A positive original BNC lower count for *rector* includes 404 allowed observations. No noun frequency was appropriated for the verb *structure*.
- A separate comparison against the exact previously committed checkpoint verified all 981 prior reviewed archive identities and all 784 prior lexical intervals. The older checkpoint-64 comparison also finds no unsafe regressions and preserves evidence of the one documented same-lexeme historical key refinement; no membership changed.
- Current replay: 986 documented archival formation scopes, 721 working keys, 791 frequency intervals; 1,670 documentary routes and 1,367 outside spelling envelopes. First blockers: 3,060 formation, 59 frequency only, 254 incomplete global horizons, 982 no admissibility, seven empty. Numerical replay had no mismatch; neither an incomplete candidate pool nor unscored independent validation is marked accepted.

### Native and independently prefixed nation branches (checkpoint 70)

- Twenty-five exact archived readings in six languages give 15 descendants of Latin *natio* and 10 descendants of the independent between-nations *inter-* formation. For example *nationality* and *international* do not merge, while *internationalism* inherits the latter branch. The archived identities and memberships were not changed.
- Twenty new original lexical frequency intervals: two French, three Italian, nine German/Spanish, one Russian and five restricted English lower counts. Held Italian *internazionalismo* spelling allocation and absent or mixed source entries do not contribute invented frequencies. No sense-specific frequency was estimated.
- The working replay comprises 1,011 documented formation scopes, 727 working keys, 811 lexical frequency intervals, 1,713 documentary routes, and 1,403 external spelling envelopes. Eight models have leaders among the currently observed candidates; two separately have an outside candidate that could overtake. No globally final representative was certified. First blockers: 3,056 formation, 62 frequency only, 255 globally incomplete after archival evidence, 982 not proven admissible, and seven empty.

### Structura and independent historical prefixes (checkpoint 71)

- Bound 50 exact current archival readings in six languages to the earlier classically documented noun or one of six distinct prefix branches. The ordinary *structura* descendants retain the noun history. *Instruction*, *obstruction*, *destruction*, *reconstruction* and *infrastructure* do not collapse into an undifferentiated modern ending. The French *obstruction* gloss does not settle its exact donor path; Italian *costruttore* is tagged as adjective in this archive, and a dictionary noun entry was not substituted.
- Added 43 lexical frequency intervals in six languages: eight French, nine Italian, seventeen Spanish/German, three Russian and six English. All 811 lexical intervals retained from the previous committed state were independently compared and preserved or tightened. The sixteen new original French source measurements are two source loci for each of eight exact lexical intervals, not sixteen lexemes. No sense-level IPM or normative membership changes.
- Replayed 1,061 scoped historical formations, 745 working keys, 854 lexical frequency intervals, 1,732 source-linked discovery routes and 1,424 outside spelling envelopes. Ten observed winners remain provisional; two separate cases have unresolved observed outside challengers. There are zero globally certified representatives. First blockers: 3,038 formation, 69 lexical frequency only, 266 missing global competitor horizon after archival resolution, 982 without exact admissibility and seven empty. Independent numeric replay produces zero differences, not a substitute for independent lexical annotation.

### Named Latin cohorts and exact source-gap partition (checkpoint 72)

- Bound 17 exact original lexical scopes across five languages to six independently attested branches, including *repugnans*, *volumen* versus *convolutus*, *vocatio*, *abstinens* and noun *clamour*. The evidence of an uncertain homographic verb reading of *clamor* is not reused. Thirteen exact original lexical frequency intervals were recovered; not a single frequency was copied from an ancestor.
- A reusable reader accepts only a digest-pinned packet bound to an identically retained archived word, part of speech, lexeme, meaning, authority, and model scope. It rejects path-like packet names, distinct meanings, non-admitted entries, and claimed frequency or membership transfers; original source, POS, and independent arithmetic checks still apply separately.
- Partitioned all 5,221 admitted exact scopes whose first formation is still unbound. 3,441 did not match an archived gloss verbatim in the pinned current dictionary; 1,075 had exact native slots but no structured ancient donor. The original source gate of each remaining case is recorded. Among single-slot recoveries the trial found 24 likely source-check targets with an earlier independently documented pivot. None is admitted solely on the spelling or the sole part-of-speech slot; only aggregate statistics, not the private review queue, are published.
- Working replay: 1,078 scoped histories, 762 working keys, 867 lexical frequency intervals, 1,747 source-linked routes and 1,437 outside envelopes. There are ten provisional observed leaders, two cases of open outside competition and zero globally awarded representatives. First blockers: 3,032 formation, 70 frequency only, 271 globally open beyond current archive, 982 without admitted proof, seven empty. Exact preceding 854 lexical intervals remain valid without regression; the independent research sample is still not scored, so no completion claim.

### Editorial paraphrase checks and exact owner decisions (checkpoint 74)

- Independently rebound 15 reviewed archive paraphrases across four languages to exact named editorial histories and recovered 12 original lexical intervals. A single modern spelling, POS, and lexical slot were only a way to find candidates, never a basis for assigning an archival meaning. Corrections to prioritization preserve all alternatives under a pivot rather than counting letters from its label as alternatives.
- Applied the owner's *format* (independent *forme* + *-at*) and *auditory* (independent *audire* branch) model decisions. Both scopes now have original lexical frequency intervals. Retained published alternative chronologies and do not count owner reasoning as independent test annotations. The exact French *contraindre* verb and *contrainte* noun do not compete in the *strig* family under the owner's non-deformation criterion; the historical trail and source numbers remain documented.
- The owner explicitly excluded only the extant anatomical French *tendon* reading from derivation-based ranking. Its archival lexical identity, historical uncertainty and sources remain, and it receives neither a model nor representative vote. No rule excludes other readings by matching spelling alone.
- Three exact *abstineo* allomorph scopes now point to their already-evidenced local model, rather than creating distinct prefix classes by the labels *ab-* and *abs-*. There are three documented metadata changes relative to the immediately prior signed checkpoint, no lexical identity losses, and all 867 previous frequency intervals remain valid. The original ancient *abs-* form remains in every source trace.
- Latest consolidated replay: 1,095 historical model scopes, 774 provisional working keys and 881 lexical intervals, 1,768 documentary routes and 1,448 external spelling envelopes. Within the 4,362 archived groups the first pending gates are 3,024 formation, 71 lexical frequency only, 277 global candidate horizon after known archive evidence, 982 without current eligible evidence, seven empty, one owner-excluded derivative-only group. Ten observed winners are still provisional, and two cases have potentially competitive outside readings. No global representative or independent validation score is certified. Production is unchanged.

### Named Italian donor roles after the owner pass (checkpoint 75)

- Eighteen exact Italian publisher readings now retain their earlier demonstrable branch, not their superficial ending; fourteen gained original lexical frequency intervals. The historical negative prefixes are independently located even where the Latin print edition writes them with a section break or a hyphen. Italian *astinenza* inherits the existing local *abs-* model rather than reopening the already reconciled *ab-/abs-* reporting alias.
- Four Italian spelling or current head mappings do not support lexical frequency allocation and remain open. The distinct senses or donor roles of photographic *esposizione*, institution-level *formazione*, technical *involuzione* and *intersezione* are not accepted by name alone.
- Exact preceding commit differential preserves all 881 prior frequency intervals without loss. The experimental replay holds 1,113 documented first histories in 790 working model keys, 895 original lexical intervals, 1,778 documentary routes and 1,453 outside spelling bounds. First present barriers across the 4,362 archived groups: 3,014 formation, 75 frequency only, 283 incomplete full candidate pool, 982 without proof of current admissibility, seven empty, and one archival group held outside derivative competition by the owner. No independent lexical quality score or final representative was certified.

### Printed classical head normalization, German roles and real Italian URLs (checkpoint 76)

- Re-screened 340 exact native historical donors previously absent in the strict ancient lookup. The pinned primary edition contains 96 printed internally segmented headwords and three unresolved homograph aliases among those candidate scopes. Forty-five exact archived native readings rejoin an already independently documented formative model once the dictionary's literal internal delimiter is recognized. The fix preserves the original head text, record bytes and independently proven role; it is not permission to infer a derivative from modern spelling. Look-alikes, several historically possible donors, and explicitly mixed recipient terms remain open.
- Recovered 34 exact F intervals for these figure/lexeme scopes, nine further German published historical roles and their nine original lexical intervals, plus four Italian head histories on canonical numbered or ASCII article routes and three corresponding lexical intervals. A technical *pendolo* history does not justify inserting its mixed spelling frequency.
- Current experimental replay: 1,171 scoped histories, 822 working keys, 941 original lexical frequency intervals, 1,828 documentary routes, 1,513 external spelling envelopes. Ten observed leaders remain provisional, three provisional pool comparisons now have potentially competitive outside candidates and no final representatives are awarded. All 895 previously committed lexical intervals survive independently. Outstanding first gates: 2,989 earliest formation; 85 lexical frequency only; 298 incomplete whole candidate horizon; 982 no admissibility proof; seven empty; one owner-scoped derivative exclusion. Independent formula replay still has zero mismatches, but the formal blind lexical validation remains unscored.

### Independent classical branch roles and alternative-source coverage (checkpoint 77)

- Confirmed 28 exact archival readings in six languages from 24 independently checked ancient lexical nodes, rather than assigning them from modern endings. Twenty-two gained original corpus-bounded lexical frequency intervals (FR four, IT three, DE/ES four, RU one, EN ten); neither an unavailable row nor a mixed role was used as zero. Underived or unrelated senses and ambiguous lexical starting nodes remain held.
- Searched all 24 revision-14 XML volumes of the École nationale des chartes [Du Cange electronic dictionary](http://ducange.enc.sorbonne.fr/), using its [pinned publisher edition](https://svn.code.sf.net/p/ducange/code/!svn/bc/14/xml/) locally. Across 90,388 entry records this found 38 historical head spellings for 43 of the 241 archived exact source gaps still absent from the classical headword lookup. These are editorial locators, not formative approvals. No original or derived article text was distributed; script and aggregate attribution/coverage metadata only. An exact English–Russian–recipient translation-group test confirmed none of the short legacy glossary candidates it checked; it did not relax the lexical identity rule.
- Current replay: 1,199 scoped histories, 849 working keys, 963 original lexical frequency intervals, 1,840 documentary routes and 1,523 outside envelopes. All 941 previous lexical intervals are retained; ten leaders are still provisional, three candidate comparisons still have open outside competition, and no globally final representative or independently scored lexical validation is claimed. First gates across 4,362 retained groups: 2,975 formation, 88 frequency, 309 whole candidate horizon, 982 admissibility, seven empty and one owner-excluded derivative-only group.

### Prioritize shared medieval donor roles and measure whole-group movement (checkpoint 78)

- Grouped historical source heads by exact shared role, with each recipient sense, membership boundary and original corpus separately checked. Thirteen Du Cange heads plus the relevant independent original modern editors support 17 exact archived histories and 13 newly bounded lexical frequencies. For example Spanish *retracción* and Italian *ritrazione* share the previously verified backward-drawing branch, not identical modern source frequencies. Ambiguous tax, controversy, or desirability readings were not repurposed for English or Italian archived glosses.
- The queue prioritizes conditional removal of the **first** gate for a whole group rather than number of lemmas found. A signed comparison of commits 6b78573651ccbddd19e8270bf4c1ce1888520aa1 to f006bf06d92a517acc83887014e74e1fc2c834ab measured 39 real groups moving beyond their first formative blocker in 907 publication-window seconds: 13 now first need exact frequency, 26 first need whole-pool completeness. No group was certified final by this diagnostic, and the short window is not a finish-date estimate.
- Working reconciliation: 1,216 source-backed first formations, 863 provisional keys, 976 exact lexical intervals, 1,854 documentary search routes and 1,534 outside bounds. Current first blockers are 2,967 formation, 90 frequency only, 315 global candidate horizon after archive resolution, 982 without affirmative exact admissibility, seven empty and one held outside derivational competition by owner decision. Prior 963 F remain valid; ten observed leaders are provisional, three observed outside competitors remain open, and there are zero globally certified representatives. The independent lexical sample remains unsatisfied. No changes to production, frequency formulas or approved source IPM.

### Interval-first prioritization, exact cached frequency replay and blind-review preparations (checkpoint 79)

- Across the fixed archive, 1,567 observed archived model/lexical-scope comparisons (1,011 distinct archival scopes) can eliminate that particular contender using a strict upper frequency bound below an existing verified lower bound, without inventing a point F. The same argument bounds 326 outside model/spelling comparisons. Equal or overlapping intervals remain contenders. This does not certify a full candidate pool, and any necessary, available source frequency is still preserved.
- Exact French source clauses and part-of-speech gates prove 25 observed outside candidates are independently prefixed formations and cannot compete in that particular other model. No candidate model or membership is automatically minted, other parts of speech remain unaltered, and current prioritized source-evidence requests after these exclusions fell from 161 to 124. Ten observed leaders are still provisional, three cases retain outside challengers and none has a global certificate.
- New reproducible opt-in exact spelling-source lookup reads 23 digest-pinned source tables and retains all 8,250,110 original rows as an internal cache with original rank, spelling, and JSON numeric type. For 1,534 outside comparison rows the uncached, cold cache and warm cache outputs have the same uncompressed digest. Individual pass measured 28.627 s uncached, 56.554 s cold (one-time build), and 0.982 s warm. These are not end-to-end timings. Invalid cache data is rebuilt from the unchanged source; local SQLite cache contents are not distributed. An actual follow-up replay tested the warm-cache path over all approved source lanes.
- Prepared a blank independent-review form and instructions, with no real family rows, protected lexemes, predictions, or labels. An untouched independent sample still needs authorization, scope verification and reviewers; the form is not such a sample and no score was run. Full acceptance remains open.
- All 1,216 source-backed formations, 863 working model keys, and 976 lexical frequency intervals from the immediately prior exact committed state remain intact. Normative memberships and production are unchanged.

### Alternate printed Latin heads and an end-to-end candidate-search benchmark (checkpoint 80)

- Looked up the exact missing Latin donors in the [open Digital Gaffiot 1934 draft](https://digital-gaffiot.sourceforge.net/) across all 28,258 A–F entries in the pinned XML. Sixteen named headwords appeared for 27 archival recipient scopes, of which 24 lacked a Du Cange locator in the exact checkpoint-79 input. This is partial source coverage, not a claim of absence outside A–F; F is not proofread. A historical headword hit by itself awards no model.
- Four of those source cohorts independently support seven archival first-formation routes. English *dormitory*, German *Dormitorium* and Spanish *dormitorio* go back to the substantivization of the shared Latin adjective. English *deflection*, *designate* and *diversion*, and Italian *diversione*, are bound only in their exact archived part of speech and lexical reading. Seven new lexical frequency intervals come independently from original source lanes (four EN, one IT, one DE and one ES), not from the Latin articles.
- Benchmarked identical checkpoint-79 inputs across four automatic operations: transitive and direct documentary search of six editions, union of the two result sets, then 23 verified-source spelling envelopes. One paired run measured 174.241 s without an application cache and 48.051 s with both warm caches (3.626×). All three corresponding gzip artifacts compare byte for byte. This does not measure cache creation, manual review or full 6.4.3/6.4.
- Current experimental replay: 1,223 verified archival chains, 868 working model keys, and 983 original lexical intervals (all 976 previous ones preserved). The search returned 1,856 documentary routes and 1,537 outside spelling envelopes. Across all 4,362 retained archival groups, 2,964 still first lack formation proof, 90 frequency, 318 global competitor coverage, and 982 have not established current admissibility; seven have no active archival candidate and one exact owner exclusion remains. No production, globally final representative or independent evaluation changed.

### Georges alternative Latin donor cohorts (checkpoint 81)

- Audited all 54,743 exact word index records and framed article locators in the [UZH release of Georges 1913, version 5](https://www.iaka.uzh.ch/de/klph/it/mls.html). Across 217 frozen exact archive gaps, 24 literal source heads gave 37 recipient-side editorial locators, 24 of which were new relative to the retained Gaffiot and Du Cange lookups. Eight whole group opportunities were identified by requiring source support for every still-missing first chain. The private lookup queue and the licensed articles have not been redistributed.
- Checked four historical cohorts against the exact recipient dictionaries. English *attractive* and Spanish *atractivo* share the independently documented toward-drawing branch. English/French *intense* and Spanish/Italian *intenso* share Latin *intendere*, prior to the adjectival participle. Spanish *portador* and *retrógrado* retain separate ancestral suffix and prefix models, respectively. The historical falconry noun *reclaim*, compound *sacrifice* and exact clothing-related sense of *vesture* are held unless their precise model or recipient role can be separately confirmed.
- Eight archival chains and eight independent original frequency intervals were integrated. Five archive groups moved beyond first-formation proof: one first needs another lexical frequency proof and four first need a full global competitor inventory. No representatives were certified. All 983 prior lexical F intervals survive exact checkpoint comparison.
- Experimental source scope: 1,231 chains; 871 documented working model keys; 991 original lexical F intervals; 1,869 discovery routes and 1,550 external spelling envelopes. Remaining first barriers: 2,959 formation, 91 frequency, 322 candidate horizon after archive resolution, 982 exact admissibility not established, seven empty, and one owner exclusion. Independent acceptance and production are unchanged.

### Historical English noun context and editorial locator expansion (checkpoint 82)

- Verified two exact English historical recipient readings with primary editorial evidence. The falconry action noun *reclaim* is distinct from the modern baggage-retrieval noun and verb. The only apparently positive noun contributor in the permitted BNC replay was in the airport reading and was refuted on the original document. No F, including a synthetic zero, was assigned to the falconry entry. Clothing/covering *vesture* is built from the independently documented Anglo-French *vestir* and native *-ure*, not assigned to the similar Latin *vestitura* just because that older noun exists. Its approved wordform reconstruction does not support a typed F, and it remains open.
- The University of Michigan [auxiliary Middle English locator map](https://websites.umich.edu/~pfs/mec/med/) supplies same-spelling/same-class locators across 465 of 1,138 English archival formative gaps. For 181 candidate groups every pending member has one unique document locator; this measures where to look, not what the dictionary supports. Full restricted entry data is not part of the working artifact.
- A separate search of 14 publisher-PDF outline indexes in the partial [Mittellateinisches Wörterbuch](https://mlw.badw.de/mlw-digital/mlw-open-access.html) surfaced 48 exact donor headings across 65 archived recipient scopes, including 37 not found in the three preceding alternative dictionary lookups. Unresolvable bookmark destinations and redirects are held. The source articles and private lookup queue are not republished.
- Two groups moved from first-formation evidence to lexical frequency. Current experimental totals: 1,233 documented chains, 873 working keys, 991 original F intervals (all prior retained), 1,869 search lead routes, 1,550 outside spelling envelopes. Records still first blocked: 2,957 formation, 93 frequency, 322 global competitor coverage, 982 current admissibility proof, seven empty and one owner exclusion. No global representatives, independent acceptance, vocabulary policy or production change.

### BAdW medieval Latin donor evidence and exact adjective-tag verification (checkpoint 83)

- Read exact articles in the [pinned BAdW PDF fascicles](https://mlw.badw.de/mlw-digital/mlw-open-access.html) against the individual modern editors, not just PDF bookmarks. Five historical cohorts confirmed eight exact archived readings. English *dental* uses the borrowed *dentalis* branch; Italian [*dentale*](https://www.treccani.it/vocabolario/dentale1/) uses the independently published local *dente* + *-ale* branch. The earlier consecutive-following component is retained for the English and French branches despite their distinct later morphological histories.
- Seven original lexical F intervals are independently supported (three EN, two FR, one DE, one IT). All 1,541 English contributor tokens for these three adjective lanes were verified to have the unambiguous original adjective tag. Frequency for the exact Italian adjective *dentale* remains unallocated because independent lexical and corpus scope checks do not yet isolate its contributor head. No sense frequency was inferred.
- Preserved all 991 previous F intervals. Current experiment: 1,241 verified chains, 878 working model keys, 998 lexical F intervals, 1,869 discovery routes and 1,553 external spelling bounds. Remaining first barriers: 2,950 formation, 94 frequency, 328 global competitor horizon, 982 exact admissibility, seven empty and one owner exclusion. Seven archival groups advanced beyond the historical first barrier; none became a final model pool. Independent validation and production remain unchanged.

### Lexicalized agenda nouns and contextual frequency for the historical holding compound (checkpoint 84)

- The [BAdW historical entry](https://mlw.badw.de/mlw-digital/mlw-open-access.html) distinguishes bare gerundive morphology from its lexicalized nominal uses. Independently checked English, Spanish and Italian *agenda* noun scopes all use the already documented shared lexicalized *-nd-* pivot; neither the historical liturgy reading nor ordinary grammatical forms are promoted. Original lexical frequency intervals for Spanish and Italian are independently bounded; the English source aggregation was not reproduced and remains open.
- The [NGML Ma fascicle](https://glossaria.eu/sources/ngml/02_NGML_Ma.pdf#page=99) independently records the lexical compound *manu tenere* and the holding/protection route. Bound three exact recipient verbs (*maintain*, *mantener*, *mantenere*) and independently recovered three original lexical frequency intervals. The 46 tagged English corpus records with an adjectival alternative were excluded from the verb's lower bound; the remaining 8,514 fully verbal token witnesses are not assigned to individual meanings.
- The experiment now records 1,247 documented first formation routes, 884 working model keys and 1,003 original lexical F intervals. Candidate discovery counts are 1,875 exact-source routes and 1,557 outside spelling envelopes. Across 4,362 ordinal archival groups, the earliest outstanding gates are 2,947 formation, 95 frequency, 330 complete candidate horizon and 982 exact admissibility proof; seven empty groups and one owner exclusion are unchanged. No production, independent assessment, or globally final representative is claimed.

### Four exact frequentative verb recipients and guarded primary-corpus frequency (checkpoint 85)

- [The English verb's primary etymology](https://www.merriam-webster.com/dictionary/dictate), [French TLFi](https://www.cnrtl.fr/etymologie/dicter), [Spanish RAE](https://dle.rae.es/dictar) and [Italian Treccani](https://www.treccani.it/vocabolario/dettare/) corroborate the earlier independent *dictare* frequentative model and the exact archived recipient verb readings. The distinct Latin *dictatus* noun and the modern English noun are not assigned to any new scope. The individual three Romance and one English frequency intervals remain lexical and independently verified.
- The shared original BNC verbal gate excludes 27 token witnesses with an adjective or noun alternative for the exact English verb. It retains 868 independent verb-only tokens; both remaining alternatives may describe different forms of the same verb, without assigning frequency to any reading. Earlier guarded English *maintain* evidence is unaffected.
- Current replay: 1,251 published-source-backed first chains, 888 working model keys, 1,007 original lexical F intervals (all prior 1,003 preserved), 1,878 search routes and 1,560 spelling envelopes. One new group moved beyond the formative barrier. Outstanding first barriers: 2,946 formation, 95 frequency, 331 global competition, 982 exact admissibility, seven empty, one exact owner exclusion. Independent validation remains unscored; no current representative is globally certified, and production is unchanged.

### German and Russian independently verified lexical glosses (checkpoint 86)

- Rebound two already confirmed archive readings using independently published modern lexical evidence. [Duden](https://www.duden.de/rechtschreibung/mental_geistig) corroborates the precise intellectual German adjective *mental* and Latin *mentalis*. [Gramota's dictionary entry](https://gramota.ru/poisk?query=%D1%81%D0%BF%D0%B5%D0%BA%D1%82%D1%80&mode=slovari) independently attests Russian *спектр* in the optical colour-band meaning and the same historic *spectrum*. The original model tokens are retained, and neither dictionary gloss is treated as a corpus frequency.
- Two independently verified lexical F intervals were added (all 1,007 earlier preserved). Current experiment: 1,253 exact first-formation histories, 890 working model keys, 1,009 original lexical F intervals, 1,879 discovery routes and 1,560 outside spelling envelopes. This batch removed two lexical gaps without changing the first gate of a whole archived group, so it does not establish a closed group, quality validation, or any production change.

### Original lexical frequency floors for high-priority French competitors (checkpoint 87)

- Independently confirmed the earlier *securus* route for two already observed outside candidates in the French *cur*, *se-* model. [TLFi *sûr*](https://www.cnrtl.fr/etymologie/s%C3%BBr) directly names the early compound, while [TLFi *assurer*](https://www.cnrtl.fr/etymologie/assurer) and the [medieval Latin entry](https://mlw.badw.de/mlw-digital/mlw-open-access.html) jointly document the later *assecurare* from the same earlier adjective. The exact book and Wikipedia lemma/class records agree with both approved inputs.
- The independent two-source lexical floors are 49.956 F for *sûr* and 55.148 F for *assurer*. These each exceed the measured incumbent *sécurité* floor of 46.120 F, but neither exceeds its upper 88.230 F. These are exact observed outside candidates warranting further proof, not replacement winners. Another candidate's unknown observations were not assigned zero. No normative membership has been awarded and no global inventory is certified.
- Experimental ranking observations now carry these two exact lower bounds separately from spelling ceilings and any eventual winner. All archival scopes and frequency evidence are unchanged; no production or independent-test status has changed.

### Prioritize a usable next evidence combination rather than a large single-source replay (checkpoint 88)

- Verified the French 2018 subtitle ZIP directory and 18 of its 188 bounded range batches by publisher ETag, original local headers and CRC. The first selected file per title gives 7,131 checked documents; inspected exact accented adjective forms next to a copula. These numerical diagnostics do not earn any lexical F: archive-wide source control comparison is still incomplete.
- A separate sensitivity calculation uses the unchanged approved source arithmetic. Even counterfactually assigning each available literal subtitle IPM fully to its target candidate, the best two-source-plus-subtitle hypothetical floors would be 83.290 for *sûr* and 84.295 for *assurer*. These do not exceed *sécurité*'s current verified upper 88.230. No single remaining literal-source scenario can decide the current competition for either exact contender. This does not authorize assigning hypothetical IPM, dropping titles, stopping a source survey required for overall closure or ruling out new documented spelling preimages.
- To close that comparison, obtain independent evidence in an additional source category/stratum and/or establish stronger verified upper bounds on the incumbent. This is a priority decision about the next collection step, not an already verified rank change. No global model, independent score, archive F or production changed.
