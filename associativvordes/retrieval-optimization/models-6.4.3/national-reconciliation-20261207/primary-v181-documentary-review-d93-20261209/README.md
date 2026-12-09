# V181 conditional BNC noun floors and model boundaries (D93)

A single pass over both English words independently verifies the following against locked original BNC XML, the legacy contributor ledger, and two disjoint sets of document controls:

| Noun | Verified tokens | BNC IPM interval | Conditional F interval |
|---|---:|---:|---:|
| stableman | 6 of 6 | 0.062633–0.062633 | 0.354819–33.947412 |
| stableyard | 13 of 22 | 0.135704–0.229654 | 0.743241–34.555919 |

The intervals do not establish a sense frequency, project lexeme ID, model, representative, or top-five result. In particular, the remaining upper bounds for outstable and stablemaster are 100, so neither is ruled out. The model registry and admission questions are unchanged. The two independent output files were byte-identical (SHA-256 `a64650a4f58ff3f02f45a890a42caf2722659d80a51cfe767d9b65228eba0a73`), and each set of exact document loci matched the independent contextual review.

The remaining nine stableyard tokens were withheld. Legacy bucket 43836 contains repeated form rows spanning multiple documents; the single token and the nearest original XML document are insufficient to establish identity. The two plausible pairs 47214/CEH and 45566/H7H agree on the target counts but their independent combined controls reach only 85/96 and 88/98 respectively, below the existing 90% gate. No qualifying archived alternate match was found.

Separate original-source evidence for nautical stade, Datei and extraordinär is preserved in `model-boundaries.json` without changing their exact glosses, prior decisions or ranking. D93 adds no counted documentary resolution; V181 remains 499 of 551 (52 pending: 44 EN and 8 DE).

Reproduce with `python -B replay.py --raw LOCKED_BNC_INPUTS --code FROZEN_STAGE643_ENGINE --source-lock LOCK --source-root LIST_DIR --sensitivity D90_SENSITIVITY_JSON --manifest manifest.json --output OUT_JSON`.
