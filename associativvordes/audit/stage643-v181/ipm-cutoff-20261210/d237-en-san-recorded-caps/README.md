# SAN/sanitas EN: six remaining D235 recorded external comparisons

Reproduces only the exact frozen D235 recorded pool (both projections). No archived row,
rank status, canonical lexical/membership frequency, metadata, or coverage is updated.
The proposed compare caps are rank-only. Raw BNC all-POS wordform envelopes include
documented forms and legacy lookup preimages; they are not frequency points or semantic
allocations. No BNC evidence of zero is inferred where the positive lexical gate fails.
Both subtitle editions are averaged within their category, then categories get the
existing equal weight. For the residual web cases the current null upper remains
unknown; a minimum-frequency label in the filename is not a recorded source cutoff.
Public interactive ukWaC counts cannot stand in for the prior locked web original.

```sh
python path/to/scan.py . bnc > bnc.json
python path/to/scan.py . dictionary > dictionary.json
python path/to/compile.py . /path/to/D235.sqlite bnc.json dictionary.json path/to/uk-prior-hold.json > proof.json
```

Audited prior UK hold is the identical existing project artifact
`closeout-replay-20261206/source-search-planning/ukwac-public-context-identity-hold.json`.
An optional diagnostic command `scan.py . uk uk-full.7z` requires the existing
authenticated raw archive, and is not an applied source by itself.

The optional audit was executed against the publisher archive SHA
`d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4`.
Its 10,938,989 unigram rows total 2,128,165,157 tokens. The verified official
original count alone does **not** link the source to the pinned approved cleanup:
none of its 133,124 published IPM rows reproduces with that full denominator.
Even permitting any common positive integer denominator, casefolded original
counts reproduce at most 58,709 rows; lowercase-only counts at most 2,745.
The original's raw occurrences or lack of them are retained as diagnostics, not
ranking frequencies. The approved cut-off remains null.

Applied to verified D236 after verifying the exact SAN projection payloads still matched D235. Both projections keep their coverage hold and all six literal recorded comparator identities. Three upper bounds improve; only phytosanitary is strictly below the current documented winner's floor. No membership, IPM grid, representative, or production configuration changes.

Separate read-only diagnostic under `deu-origin/`: the Leipzig 2011 mixed-typical corpus wordform inventory agrees exactly with 315,616 approved DEU entries under lowercase literal comparison, including the distinctive first 40 frequency fingerprint. The approved integer mass reverses exactly at 6,434,732, unlike the untransformed raw mass. This is strong identification of the original corpus, not reproducibility of the adapted lemma transform. It does not justify any zero or coverage cutoff for the 597 unresolved German source pairs. Re-run the census against D236 with the approved tracked DEU JSON and the publisher's `deu_mixed-typical_2011_1M.tar.gz`.
