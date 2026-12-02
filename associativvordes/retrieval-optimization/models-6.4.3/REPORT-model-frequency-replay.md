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
