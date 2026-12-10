# D196: batch English recorded-pool upper bounds

The proof streams the full ukWaC native sorted lemma archive, reconstructs the
original English lookup-derived outputs for both subtitle editions byte for
byte, and checks all three approved lists. It adds conservative recorded
spelling envelopes (including case, punctuation, and inflection variants or
supersets). No BNC frequency is assumed: its category remains unbounded.
Multiword cases are not inferred from a missing unigram.

Each model is recomputed independently in both projections, with every
retained competitor and any unresolved coverage gate checked first.
Equality still blocks certification. The original opponent rosters, assigned
frequency values, association scores, memberships, and production are all
unchanged. This is not a global index acceptance.
