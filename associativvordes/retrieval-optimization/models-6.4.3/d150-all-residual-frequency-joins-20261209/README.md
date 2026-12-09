# D150 — V181 residual source-frequency joins

Input queue: D141 residual-worklist.jsonl, SHA-256 b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015. Baseline D149 1d619a90023e3ce9c1de9d7d7fa3bb2917bb827c.

Executed a complete read-only replay on all 46 scopes / 38 distinct language-head keys. Eight locked frequency files, 152 head/source joins and 184 scope/source joins. 81 retained positive head/source observations, 71 absent. Three original Hermit subtitle sources and two original WaC sources: 108 original bucket joins, 77 positive, 31 zero named buckets, 256 contributing source rows. All 60 retained positive observations in those five original corpora matched the approved rounded IPM exactly. 17 positive original bucket observations were absent from the retained lists. Raw bucket zeros are not semantic zeros. Original lookup outputs may conflate senses and POS; WaC source denominators are the historical approved denominators. No new semantic IPM, model ranking or membership inferred.

Source artifacts: locked EN 16004389150; locked DE 16004307507; original subtitles EN 16010873212, DE 16010803232; WaC EN 16010188686, DE 16010219617. Preserve all per-source values and exact scopes. Do not combine with V196/V197 without the corresponding exact databases.

Locally generated replay.py SHA-256 0ee9156a55ccbcf851913cfe841160fb49d5a7ba42516be2188a7e19aab2ad02; receipt.json SHA-256 0c417c45f3a412c5f9124e80d2908a1d6eb84d560426a2a715c8396fbb688dd3. The detailed output and executable are supplied separately with the local checkpoint archive. This commit documents the verified run, not a normative index change.

Canonical writes: 0. Closed scopes: 0. V181 remains 505 documented / 46 unresolved. Do not mark the stage complete from a frequency-source join.
