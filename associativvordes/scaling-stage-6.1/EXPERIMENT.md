# Stage 6.1: measured source-native experiment and gate

## Outcome

The original owner review of stage 5.5 is closed; owner-decisions.json remains the decision record. The experiment ran on real data, with all six languages. **The requested full normative-index scale gate has not passed.** The denominator used here is an explicitly bounded source-native proposal universe, not the complete Interal normative element universe. The frozen membership engine does not have a general source-to-reviewed-proof compiler for unseen elements. No production changes, no altered F/A/P thresholds, and no new confirmed membership assertions.

## Actual sample and sources

EtymDB: 1,885,106 native values, 79,711 parent groups, 724,906 published relations; 219,619 parent anchors reaching a control-language value. Select the first 2,197 by SHA256("interal-61-native-v1:" + native ID), tie by ID; 1.000369% of this **source-native** universe. All descendants along published native edges are visited without depth caps. Neither cognate edges nor source stem links constitute a proof of derivation. The GLeMM lock covers 2,802,615 source rows (12 files) and 935,814 spelling/POS carriers. Vasmer: 18,279 articles scanned. All 23 approved frequency sources, 8,250,110 rows, verified against original pins. Historical Wiktextract counts remain separately recorded; raw archives could not be materialized. Global canonical lexeme, sense, head and normative-element counts remain unknown; do not sum overlapping sources. Full family-index-v5 and current working register are not the global normative denominator.

Integrated SQLite contains 9,442 candidate occurrences, 8,327 distinct EtymDB IDs, 15,041 published-edge observations, 105,244 retained raw GLeMM observations and 134,931 links, 63 Vasmer articles and 66 links, 9,825 conditional spelling-frequency profiles, 38,742 source observations. All 9,825 F intervals independently recomputed with unchanged category weights and formula. Exact or projected spelling frequency never establishes a sense-level IPM. All 9,442 candidates are explicit unassessed membership states; no model, representative or A/P claim. Confirmed membership precision, recall and F1 are not estimable.

## Retrieval comparison (working registry, NOT independent gold)

75 differing headings from the 180-family working register against the 140-family etalon; 5,992 distinct known working spelling/family/language carriers. Comparisons are performed after source-only retrieval. Distinguish spelling retrieval from scope-specific membership.

| Language | Reference | Baseline | + EtymDB | + source stems | + unrestricted components |
|---|---:|---:|---:|---:|---:|
| en | 1215 | 1087 | 1100 | 1122 | 1149 |
| de | 832 | 658 | 675 | 678 | 700 |
| fr | 1046 | 832 | 882 | 926 | 957 |
| es | 1035 | 752 | 794 | 818 | 824 |
| it | 1030 | 734 | 778 | 812 | 826 |
| ru | 834 | 435 | 460 | 532 | 576 |
| Total | 5992 | 4498 | 4689 | 4888 | 5032 |

Source-stem channel yields 1,025,021 proposal pairs versus 21,941,606 unrestricted component pairs. Giant components (English 160,639 carriers; Russian 145,325) arise from joining multiple source stems via ambiguous endpoint spelling/POS. Retain all source evidence and separate proposal channels; do not allow component membership to establish a linguistic identity or accept a family membership. Full closure still misses 960 working reference carriers; no inferred negative labels from unlisted candidates. The faster 5.2 matcher agreed with its exhaustive reference on 5,126 sampled spellings. Russian EtymDB stores transliteration: exact published source projection restores frequency proposals for 301 of 383 sampled Russian candidate occurrences, with 260 GLeMM and 58 Vasmer matches. These remain unaligned source-native proposals.

## Reproduction and restart

Use Python 3.11+ and SQLite. Exact artifact IDs and SHA256 pins, Git blobs and results are in experiment-gate.json. Download the named ZIPs from GitHub Actions by ID (save as github-actions-artifact-ID.zip); validate checksums. Extract anchors.sqlite from 15479381145 and graph.sqlite from 15477339867. The original owner-supplied GLeMM archive has SHA256 192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40; regenerate glemm.sqlite using glemm_index.py. Use the exact registry review13 DOCX, extract its embedded xz-base64 registry_review13.tsv (hash checked by component_search.py), and register-queries.json.

    python verify_native_artifacts.py ARCHIVE_DIRECTORY
    python evidence_join_projected.py anchors.sqlite glemm.sqlite CROSS_OUTPUT
    python component_search.py glemm.sqlite graph.sqlite REVIEW13.docx registry_review13.tsv ARCHIVE_DIRECTORY register-queries.json COMPONENT_OUTPUT
    python stem_search.py glemm.sqlite COMPONENT_OUTPUT/components.sqlite STEM_OUTPUT
    python integrate_experiment.py anchors.sqlite CROSS_OUTPUT/cross-source.sqlite graph.sqlite ARCHIVE_DIRECTORY INTEGRATED_OUTPUT

Component and stem builders support --language to commit one complete language and resume without reprocessing it. The measured component/stem runs used order en,de,fr,es,it,ru, with a separate invocation per language. Physical SQLite hashes can vary with order or SQLite version; the pinned replay requires the exact measured DB bytes and fails closed on mismatch. The integrated version checks foreign keys, row counts, source-profile scope and arithmetic. It writes the receipt before the database rename; rerun the same command to recover from either publication interruption. Repeat, both rename interruption points, and modified checkpoint rejection passed locally. Archive replay also passed missing-source/corruption/reverse-order checks in previous CI. Retain the prior version for rollback; do not replace production.

Source-native prefixes 5%, 25%, 100% = 10,981 / 54,905 / 219,619 anchors, respectively. Their exact SHA256 ordered ID lists are in the manifest. native_anchors.py --percent produces the deterministic larger prefix in a **fresh output**; existing different-fraction checkpoint is intentionally rejected. These prefixes do not authorize stage 6.2 or assert typed normative representativeness.

## Performance and limits

Local quota 4 CPUs, 4 GiB RAM. EtymDB hosted first graph/sample run 7.97 s (load 7.06 s), peak 1,097,396 KiB; repeat 6.96 s. GLeMM initial indexing 22.99 s, 798,863,360 bytes. Source graph 13.28 s. Cross-source join 27.25 s. Component per-language sum 31.56 s, stem per-language sum 26.16 s. Integrated SQLite 114,720,768 bytes, 3.35 s, peak 189,444 KiB. Per-language frequency times and actual peaks are in manifest. Only the native anchor pass supports a tentative linear scenario: fixed 7.06 s + 0.908 s at 2,197 anchors; assuming equal mean work, approximately 11.6 / 29.8 / 97.9 s for larger native prefixes. This is not a forecast of the full normative, evidence-review, or membership/model pipeline. No mean-memory, model inference cost, or full cache-hit rate measurement is asserted.

## Gate and durable data

Large local SQLite databases are not committed as Git blobs. Record exact checksums and retain original source archives; hosted artifacts expire, and durable storage for GLeMM and the local integrated DB remains a blocker for remote-only reproduction. The remote audit checks real native, source-graph and frequency artifacts; the GLeMM-dependent builds and integrated DB fault tests were executed locally. This is an experiment with a negative scientific acceptance gate, not a successfully completed 6.1. Before 6.2: recover exact raw sources; enumerate typed potential normative elements; compile verified lexical identities, correspondence and semantic proofs for unseen families; independently assess positive/negative membership scopes, models, representative selection and A. Do not reopen owner decisions, use independent labels for tuning or silently change the methodological denominator.
