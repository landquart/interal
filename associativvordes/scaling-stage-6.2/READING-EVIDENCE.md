# Stage 6.2: exact source-reading evidence and scoped documentary review

Rebuild the reading layer from the prior measured proposal index and exact proof cache:

```sh
python reading_evidence.py experimental-proposal-index.sqlite proof-cache.sqlite documentary-reading-review.json out
```

All 43,026 candidate occurrences and original source articles are preserved. 51,981 native reading slots and 81,760 candidate-reading links are indexed. Source-native reading IDs include edition, archive hash, physical row and slot. The unmarked status does not establish a canonical lexeme. Explicit form-of/alt-of and missing-gloss records remain present.

Three target alignments were documented; 66 candidate occurrences and 111 reading pairs are exposed in `aligned_candidate_review`. The 14 reviewed exact source readings include 12 admissible, one excluded and one deferred due to competing historical analyses. Previously reviewed sonnet readings are documentary reconfirmations, not new memberships. The sonus source gloss is absent; the proposed alignment is justified by exact source article chains, not an asserted native sense identity. Canonical identities, final models, and full normative classification are not inferred.

The experiment is reproducible and is **not** scientific acceptance. Two builds were byte-identical. Three corruptions (wrong slot, target, article hash) were rejected before publication. No prior status or production index was changed. See `closure-gates.json` for remaining unmet criteria.
