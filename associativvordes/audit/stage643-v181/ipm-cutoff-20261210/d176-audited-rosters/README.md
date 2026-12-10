# D176: archived recorded-pool census replay

This batch validates and applies 43 separate national rosters in both projections of D175: 39 with unchanged historical/current recorded opponent rows and four where a subset is preserved as exact rows in an owner-routed child. These are models, not new families or member approvals.

The retained audit compares every explicit archive roster with its pre-owner and current counterpart. An absent archive is not an empty archive. All historical admitted membership IDs are reconciled over every owner split, and their live lexeme, sense, spelling and destination are checked. Where multiple senses share a lexeme, the historical bound must be identical across the exact archived membership scopes before counting its candidate once.

The routed audit covers TAG, TRAH, SCRIB and VEN and eleven external candidate rows across them. Each moved row has an exact V181 census and remains once, byte-for-byte, in its documented child pool; every remaining competitor in the original model must have upper F strictly below the selected lexical candidate's lower F. Child rows and all membership and frequency tables are unchanged. Strict choices are against the recorded pools only; global coverage is still open.

Rebuild the packet with `build_proof.py V181.sqlite D175.sqlite D175.json proof.json`. Replay with `apply_audited.py D175.sqlite D175.json proof.json output.sqlite receipt.json`. `validate_rejections.py D175.sqlite proof.json` confirms rejection of a lost archive opponent, incorrect source hash, changed retained cap and missing owner event.
