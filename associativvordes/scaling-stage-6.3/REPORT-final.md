# Stage 6.3 — final source processing and review handoff

The 25% finite source frame (58,496 / 233,933 units) was processed. Local GLeMM recovery used the exact owner-supplied pinned archive. All 12 files and 2,802,615 raw rows were checked; the independent raw replay reproduced every matched byte sequence and link, including the 5% projection. Local results are distinct from the earlier successful GitHub runs.

| Scale | 1% | 5% | 25% |
|---|---:|---:|---:|
| Units | 2361 | 11711 | 58496 |
| Candidates | 9595 | 43026 | 223448 |
| Native links | 15041 | 69333 | 357218 |
| RU/DE readings | 14874 | 51981 | 131591 |
| GLeMM links | 135863 | 575933 | 2987950 |
| Frequency profiles | 8754 | 31676 | 89783 |

The final local bundle includes the catalog, raw-evidence shards, local replay/audit scripts, source receipts, prior decisions, diagnostic review and workbook. The bundle is delivered to the owner via the conversation, with exact size and checksum in final-local-receipt.json. It is not claimed to be uploaded to GitHub. All 11 catalog shards verified. No changes to production, the shared engine, methodology or score thresholds.

Integrated run without GLeMM: 293.52 s; prior-decision and incremental source audit: 99.98 s; native clean/recovery: 22.63/10.18 s; local GLeMM raw audit: 26.41 s. Individual parent/child peak RSS is not aggregate machine memory. Frequency comparisons on the same runner: 23.78 s and 31.27 s at 5% and 25%, respectively. Complete wall time across machines including source transfers is unknown. The 100% configuration is a proposed engineering scenario, excluding linguistic adjudication and model inference. No full-scale run is claimed.

The 48-case diagnostic is fully annotated as a source-proposal diagnostic (12 self, 13 unsupported, 8 partial, 11 unresolved, 4 documentary relation). This is not independent normative gold. Four rows are passed to the owner for a specific decision; no earlier decision is changed. The 25% source catalog has 223,448 candidates and no newly promoted canonical members/models. Quality of new normative membership, model coverage, representatives, and independent precision/recall/F1 remain unestablished. Do not equate complete source processing with full linguistic acceptance. Historical source snapshots not used in 6.2 are not an additional arbitrary blocking requirement.

No npm engine change was made. Previous CI runs tested their own SHAs; the local GLeMM receipt is not a claim of remote GLeMM execution. Remaining acceptance work is recorded explicitly.

## Owner decisions — 02.12.2026

All four review tasks resolved (five language-specific lexeme decisions: four inclusions, one exclusion). See owner-decisions.json and docs/index-membership-policy-20261202.md. Nine candidate IDs and four exact source-reading locators were checked locally against the immutable 25% catalog. In particular, French luzerne has EtymDB gloss “lamp”; the owner's accepted plant sense is separately scoped by the dictionary reference, not merged into that native reading. No canonical IDs, scores or models invented. The historical bundle is unchanged; apply the versioned decision overlay. Ten preliminary readings from stage 6.2 require recheck because they were excluded on semantic grounds. Explicit owner decisions from 6.2 remain unchanged. The owner handoff is closed; complete revised-policy algorithm migration and quality evaluation are not claimed. Production unchanged.
