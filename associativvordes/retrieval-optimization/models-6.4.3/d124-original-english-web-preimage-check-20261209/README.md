# Stage 6.4.3 / V181: compare explicit web corpus transforms

Test six spelling transform hypotheses on all 10,938,989 rows of the
pinned authentic ukWaC archive and all 133,124 exact integer counts
reconstructed in D116. Plain lowercase matches 58,709 approved
buckets. Trimming edge punctuation improves exact parity to 88,296,
but remains below the approved count in 5,186 records and above in
39,642. Accent-dropping variants are not a validated transform either.
Do not interpret the best fit as documented source lineage.

Fanac has 83 original lowercase tokens and 84 under the tested
edge-trimming variant. Named close spellings have no observed entries
in the checked transforms. Dividing 84 by the reconstructed approved
denominator gives about 0.04734 IPM, a conditional scale illustration,
not an approved-source bound or an exact sense/lexeme frequency. The
tested transformations not reproducing the approved list is why this
cannot trigger the 48.937261 IPM condition from D123.

Anime and undercurrent diagnostics likewise preserve exact contributors
and expose differing transformation boundaries; no approved frequency,
ranking, or membership was changed. Two independent runs matched.
