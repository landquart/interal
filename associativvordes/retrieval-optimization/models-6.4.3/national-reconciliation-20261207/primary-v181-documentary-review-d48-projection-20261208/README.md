# Reproducible V181 documentary projection after D48

This package builds an additive SQLite review index of the exact source identities only. It is not a reconstruction of either historical index database and does not apply admissions, frequencies, or model ranking.

Use the original V181 remaining.jsonl.gz, D1 reviewed-proofs.jsonl.gz, D2 evidence-ledger.jsonl, and the unchanged concatenation of the exact proof extensions D3 through D48 in order. Rename the D11 script extend_review_with_etymon.py to validator.py in the same directory as the following script (or copy it there without alteration).

    python3 replay_documentary_projection.py remaining.jsonl.gz reviewed-proofs.jsonl.gz evidence-ledger.jsonl extension.jsonl documentary.sqlite

Both independent runs with SQLite 3.53.1 produce the byte hash in projection-receipt.json. SQLite integrity passes; the replay rejects duplicate exact positions and refusing to replace an existing output preserves the earlier snapshot. The checked projection has 378 documentary model references, 22 documentary other-etymon positions with no model, and 151 open positions. Different etymon documents a scope, not an instruction to change previously approved memberships. Exact keys include family, census key and all five source fields. No accepted bindings or representative rankings are projected from homographs.
