# 2026-12-11 — regression of the numeric aggregate IPM

Read-only diagnostic; no source, membership, formula or production changes.

## Reproduction and evidence

Historical implementation: e924caed1e6944ef286ecb15d41b916214033267 (29 November).
Changed implementation: c1b95a3d13380cd56f23cdfe12fcd3bfba15f691 (D349).
Residual IDs: final-source-lock-audit-20261211/{rnc,ruwac,lexique383,lexik}-acquisition.tsv under the current experimental audit branch.

Compare the historical and changed lookup/aggregation policies **on identical historical source tables**. This isolates a software change from corpus migrations. It is not a claim that the resulting numbers were previously persisted in a particular SQLite file, and it does not certify lemma/POS/sense-level IPM.

For each of 620 distinct Russian lexical IDs in the union of the two residual Russian source manifests, read all 3 historical JSON tables from the pinned 29 November commit. Apply the historical loader's positive numeric map, trim/lowercase/NFC normalization and NFD U+0300–U+036F removal fallback. Historical missing entries are zero unless the source descriptor/filename flags truncation (the ruWaC file does). The changed policy treats an absent entry in each of the 3 sources as unknown. Compare the numeric aggregate and F, keeping the three source observations distinct. Each category has weight 1/3 for Russian.

| Source | Historical records read | Residual Russian IDs with positive spelling lookup |
|---|---:|---:|
| Russian subtitles | 496976 | 397 |
| RNC | 52379 | 0 |
| ruWaC | 162487 | 380 |

Results: all 620 Russian IDs evaluated; 380/620 historically receive a positive aggregate IPM and numeric F, while the changed policy on the same tables returns a null aggregate and F point. The remaining 240 already lacked a complete historical numeric aggregate under the old truncation rule.

Examples (original source IPM, not updated subtitle/ruWaC migrations):
- ректификация (et11:lexeme:10012): subtitles 0.006538, RNC not observed, ruWaC 0.180227; historical aggregate 0.062255 and F 1.0059002708812004; changed aggregate null.
- сальса (et11:lexeme:10178): 3.027243, not observed, 0.113325; historical aggregate 1.046856 and F 8.76353055746332; changed aggregate null.
- эндоскоп (et11:lexeme:10377): 0.196149, not observed, 0.253274; historical aggregate 0.14980766666666666; changed aggregate null.
- эндоскопия (et11:lexeme:10378): 0.555756, not observed, 0.283312; historical aggregate 0.27968933333333334; changed aggregate null.
- сегментация (et11:lexeme:10456): 0.052307, not observed, 1.160555; historical aggregate 0.4042873333333334; changed aggregate null.

The RNC source has the identical Git blob a82fc72b9f4f04a93f7ab112e033a5c624bd4804 from its initial 15 June import (498481fd2deb25c568ed812b2dabee612df5c6b9), 29 November, and the current audit branch. It is not a loss of these original bytes.

## Exact mechanism

In the older frequency-loader.js, missing entries in the RNC and subtitle tables could be treated as numeric zero. In the D349 implementation they become null because the source is recognized as incomplete. meanNonZero returns null for a category containing an unknown input; frequency_score then becomes null and the return expression explicitly sets combined_ipm to null whenever frequency_score is null. Thus positive observed source contributions no longer produce a numeric overall output. The positive observed source values themselves are not erased by this branch. Retain the source observations and interval outputs; do not restore an uncertain point by silently substituting zeros.

## French scope and limitation

106 distinct French IDs; original Lexique383 (39845 records, 0 positive recorded-word matches), French web (119708 records, 76 matches), LeXiK (133902 records, 96 matches) were readable. The historical French subtitle file could not be retrieved through the connector (404 on the requested repository refs). No complete French aggregate replay is claimed. The 380 count is a controlled positive-to-null aggregate result for Russian, **not** a recovery of 380 of the 736 missing source-specific exact IPM. Earlier D338 compared V181 onward and cannot exclude changes before that checkpoint; the 6 December full-replay receipt explicitly reports original_predecessor_bytes_reproduced=false and unknown_IPM_upper=13031.

No production modifications, no fabricated source frequencies, no source-specific recoveries asserted. Methodology unchanged. Next unresolved research question: determine whether the user-visible prior values in question were aggregate IPM, source observations, or separately persisted prior exact lexical IPM, and inspect earlier preserved data accordingly.
