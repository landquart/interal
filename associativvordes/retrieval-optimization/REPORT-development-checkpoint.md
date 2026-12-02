# Stage 6.4 — retrieval optimization checkpoint, 2026-12-02

## Scope and status

Continuation of checkpoint `11fa90a211f3bb3c5b4e6b9286628d0aa345e9c6` under the revised plan. Do not rebuild the full source catalog or production index. Development optimization only; internal validation labels were not opened or used for tuning in these experiments. No canonical membership, exclusion, lexical identity, frequency formula, model selection or production configuration is changed. Membership requires documented etymological relation and non-deformation under the revised owner policy; retrieval is not evidence of either by itself. Target-meaning association is assessed separately.

## Verified development results

Denominator: 7,108 registered development reference records. Old v2: 931 exact hits (13.10%). The old row-level overlay was unavailable, so exact intersection with that baseline is unknown. All rows and counts below are retrieval diagnostics, not independently validated membership recall or precision.

| Experiment | Exact hits in union | Coverage |
|---|---:|---:|
| V5 only | 462 | 6.50% |
| V5 + native graph/formal/edit-one | 3,285 | 46.22% |
| + dictionary forms/typed links/derived slots | 4,909 | 69.06% |
| + V5 ancestor alias reanchor | 4,915 | 69.15% |

At least 3,984 of the new union's matches were absent from the old v2 set; theoretical union with old v2 is 4,915–5,846, not an observed merged result. 2,193 development records are not found by the new union: 1,522 exact source carrier but no family route, 2 native casefold-only carriers, 669 no exact carrier in the checked sources. The latter is not evidence of absence in GLeMM or other unprocessed sources. The 1,549 old internal-validation misses are reserved, not optimized here.

| Language | Found | Total |
|---|---:|---:|
| de | 677 | 875 |
| en | 1279 | 1595 |
| es | 781 | 1299 |
| fr | 878 | 1249 |
| it | 710 | 1301 |
| ru | 590 | 789 |

Native graph: 1,885,106 records, 811,533 expanded edges, 112 development queries. Two original dictionary editions: 4,081,171 rows; 1,862,157 articles in control languages. Reanchor generated 267,116 distinct pairs and just six new reference hits; keep as fallback, not a compulsory expensive route. Edit-distance-one was an exploratory retrieval channel, not a methodological acceptance threshold. Formal substring matches are proposals only. No propagation across a whole GLeMM connected component is authorized.

Structural replay: 5,272 source relations inspected with unchanged exact preservation predicate, 885 exact structural relations (459 transport, 2 prefix, 424 suffix), 73 source paths (6 reviewed seed unique native spelling, 67 unverified anchor scope). The other 4,387 relations lack this specific exact proof; they are not classified as deformed. Paths do not constitute newly approved canonical memberships. Ten predicate controls passed.

## Integrated development overlay

Tested code SHA: `bbc70a279dada718a69f6e6d0637876354043543`. CI [46778453548](https://github.com/landquart/interal/actions/runs/46778453548) success: syntax checks, immutable artifact recovery, exact union audit, SQLite integrity and foreign-key checks. 1,534,294 unique query/language/spelling pairs, SQLite 69,361,664 bytes, integration 23.86 s, SHA256 `a85209713a42552cbe9782ddef9fb6dcf9bb694e5046e3263ced154f7a3257c2`. These are candidate spellings, not distinct validated lexemes, heads, or memberships.

Priority queue is an experimental engineering choice; it never changes membership criteria:
| Priority class | Pairs | Reference hits |
|---|---:|---:|
| exact_structural_path | 56 | 12 |
| typed_source_route | 12773 | 501 |
| explicit_derived_route | 159934 | 814 |
| legacy_index_route | 77403 | 296 |
| formal_or_approximate | 1075082 | 3286 |
| v5_ancestor_fallback | 209046 | 6 |

Prior scoped decisions were preserved separately: eligible retrieved/not retrieved 59/3; excluded 27/11; unresolved 6 retrieved. Excluded proposals do not become accepted memberships. No precision estimate from these reference hit ratios, since unlabelled pairs are not negative examples.

## Immutable artifacts and replay

| Run | Artifact ID | SHA256 (ZIP) |
|---|---:|---|
| 46773584096 | 15554190057 | 0a69b6f6fb2e42d68cade5ec363f6b1eb2779084db8f7ca17435b437aa0793de |
| 46775942111 | 15554431615 | 5484f94439bc72b22893045e387abab247332bfc90d4e3fcfbfcefb1f53f219b |
| 46776369998 | 15554718659 | cc1ecf0c9047ef36e20e12fd82e5fc312f1efc65a89ccbb6c0523c7b8c5e0220 |
| 46776904350 | 15555770254 | 789b4a5e07a8b49cb0bf1e028d1221a6ad54286a5738b517de576d131802f431 |
| 46777646409 | 15554868412 | a0bb655837b3eaf17cab301f031c361caccf32edeed633610b28eae5210bcc6b |
| 46778015770 | 15554393702 | 1b6321899a4a2b1a69003a04d49bbea85047c06c35c086182a336b5dcfa5e4f4 |
| 46778453548 | 15555309658 | d5032cfec65733ac6fcdecb0a9ce1b476e8228ee2e49a8500d35e1c79cea0f3d |

Download integrated artifact: https://github.com/landquart/interal/actions/runs/46778453548/artifacts/15555309658 . GitHub retention expires 2027-03-02; external long-term preservation is not confirmed. All source locks are in the experimental code and workflows. Replay only missing targeted stages, then integrate these published overlays. Shared engine unchanged; full npm test not rerun for isolated experimental modules; previous engine test remains separate.

## Remaining blockers and exact resumption point

1. Original GLeMM ZIP (32,323,184 bytes; SHA256 `192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40`) is present in prior conversation/library metadata but raw-byte materialization is denied. Official pinned Git recovery and twelve pinned raw URLs both failed with Empty reply from server (runs 46777184593 and 46777368918). Targeted morphology experiment code is committed; no synthetic substitution or numerical GLeMM claim. Recover the exact source before its experiment.
2. Prior `Interal_6.4_policy_retrieval.zip` and `Interal_6.4_catalog.zip` are similarly inaccessible as raw bytes. Need original `family-routes64-v2.sqlite`, `family-morphology64-v2.sqlite`, `experimental-index.sqlite` to reconcile row-level old-v2 coverage, preserve existing evidence and classify precisely the original 7,726 misses. Do not reconstruct baseline from aggregate numbers.
3. After deterministic morphological retrieval and reconciliation, use evidence-bound language-model investigation only for still unresolved cases. No LLM bulk adjudication or independent validation has been completed here. Candidate precision and membership recall are not established. Do not claim stage 6.4 completed, do not assemble final production index or run final acceptance until the corrected plan's remaining criteria are met.
