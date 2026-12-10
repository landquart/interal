# D191: German frequency bounds across the recorded pools

One batch of 18 spelling envelopes per native corpus evaluates 13 models in both
the model and working projections. Two identical local source replays and two
identical local SQLite builds are required before publication. Source hashes and
the normalized SQLite receipt are checked independently by GitHub Actions.

For deWaC the complete original sorted lemma list is scanned; the broad spelling
envelope accounts for case, diacritics, separators, and plausible inflections.
This is never tighter than counting 99 observations at the verified cutoff for
omitted lemmas or than the sum of retained approved spelling variants. For
German HeRMIT 2018 the original historical lookup produces all 829,144 pre-cleaning
lemma totals byte-identically. Each envelope includes every input or projected
lemma matching it and every approved spelling variant. A one-token pad prevents
assertions of an exact zero. Both normative sources remain unbounded. The
existing category averaging, scoring and weights are preserved.

Strict dominance is checked independently in both projections. Every recorded
opponent, including both typed and untyped entries when present, stays in the
original roster; the narrower effective bounds are recorded in the proof ledger.
Any untracked overlapping opponent, previous unresolved coverage or internal
rival blocks the comparison. The uncertain noun Fundi/Fundus is not narrowed.
No lexical, membership, association, sense-frequency, or production data are
modified. This is not a completeness certification for 6.4.3.
