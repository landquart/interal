# Stage 6.4.3 — last three working dispositions and automatic IPM replay

Pinned predecessor: 94f5abbe6ac4c7b615b87c945bd510903ec5ec9f. Exact input SQLite SHA256 from predecessor receipt: eef0125e48374dd6bcfe14ff7915daf394d1faf4966cb59fbbc5b6d5e1a2181e.

- solvant: research preference learned -ant, retain dissolvant alternative.
- cedural: no demonstrated first formative; candidate and protected membership retained.
- héritage: research preference hereditas (-itas); retain original commissioned conflict.

Generate the exact ledger:
```sh
python resolve3.py ../resolve25-20261206/remaining-25.jsonl.gz three-decisions.json
python -m unittest -v test_auto_ipm_rank.py
python auto_ipm_rank.py --index /path/to/index.sqlite --index-sha eef0125e48374dd6bcfe14ff7915daf394d1faf4966cb59fbbc5b6d5e1a2181e --source-root /path/to/locked-lists --decisions three-decisions.json --decisions-sha 8e8ed6cb93b01afa805ef242b48b7676d35472985d17da3d7a47ef66f67f3c5b --out /path/to/new-output
```
Use source root containing language folders and all files listed in input SQLite ipm_source. Optional --evidence /path/to/verified.jsonl.gz --evidence-sha SHA imports source-locked verified lexical IPM. Optional --prior-rank and --prior-rank-sha preserve recorded competitor lanes. Missing sources fail by default; --allow-missing retains old evidence without treating missing lists as zero. Output includes a separate SQLite copy, source observations, finite F-only rank, conditional working rank and receipt. No arbitrary tie-breaking or sense-frequency transfer.

Validation: 5 local targeted fixture tests passed, including repeated replay identical output, source lock failure, absence and homonym handling; representative selection independently reproduced all 3695 earlier direct-review model candidate pools (0 mismatches). These are not a full current index replay. Current SQLite and all locked list bytes were not accessible in the execution environment, so no current real IPM rows changed and no current full index or CI validation is claimed. Historical certainty, protected conflict, broader competitor coverage, and stage completion remain uncertified. Production unchanged.

Local script SHA256: cddc86c71423c10e6a5ebec77bb9eee9205fe7f7519116a0d42091fe35543b39.
