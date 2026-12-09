# Stage 6.4.3: reproduce the complete approved English web frequency source

The original archived ukWaC upload and the official WaCky release matched
throughout (49,027,125 bytes). The cleaned source originally entered
the project at 0d90e2c0fd50e7133a4d7b4620ec43b2456fabd6. Run
`exact_ukwac_replay.py` with that original archive and the approved
web list. It scans all 10,938,989 original rows and reconstructs the
min100 ranked list at the existing denominator of 1,774,340,186.
The two inputs were independently replayed and reproduced the complete
5,709,724-byte approved JSON, including every rank and value. The
raw source identity and all published values are therefore connected
by a reproducible procedure, not an extrapolation from numerical fit.

Then `fanac_prune.py` combines the verified named-spelling web cap
(83 tokens, 0.046778 IPM with outward rounding) with the earlier
independently replayed BNC and subtitle inventories. Using the
unchanged project frequency engine, this proves a strict inequality
`F(Fanac) <= 0.2670170653 < 22.8414923148 <= F(active)` for that
named competitive branch. This does not assign an exact lexeme/sense
count, certify the model's global winner, assert an arbitrary
unattested spelling, or delete an index member. The overall
documentary tally stays 505 out of 551; no production data changed.
