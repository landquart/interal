# Primary V181 documentary candidates after owner archive recovery

The original V181 archive and exact 551-slot queue were hash-verified. There are 334 English, 140 primary German and 77 supplementary German slots. This folder contains a review dossier only. Current V181 requires the verified V180 SQLite base to apply the already received V181 delta. The conditional reconstruction is not a substitute.

The candidate proof records preserve exact family, reference, source record, meaning ordinal and source identity. They include assignments supported by documentary sources, separate historical etymons, and explicit holds. Candidate model IDs and active memberships still require validation against the exact V181 database. No candidate is admitted and no recorded frequency, ranking, protected decision or queue state has been written.

No overlap was found between the recovered unresolved slots and the 50 supplied previous V181 proofs or the 118 checked conditional Git proof files. Run
`python3 check_dossier.py <V181 remaining.jsonl.gz> overlap.json en-distinct.json.gz en-positive.json.gz de-documentary.json.gz`
to re-create the exact structural receipt (stored as deterministic gzip).
