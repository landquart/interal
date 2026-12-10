# Leipzig DEU transform provenance audit

The original 2011 mixed-typical 1M archive used here had already been fingerprinted
in the preceding D237 audit. This audit resolves three repository artifact identities:

| Stage | Commit | Git blob |
|---|---|---|
| May 2 rounded wordform output | f225974deda3d5d5016615418ed7f373c9dbb1fc | 53f801cd79f10aa07c9e78e38ce09a3447459401 |
| May 2 uncorrected lemma output | 0ae5fa5e9bf7a2aca069146b14f732038397839b | bbfd2640b71c1c915f833b7b31ec3fec16727e |
| June 15 corrected approved output | 4e9ecbdd6bda6a88406e6f0e273fddfdb590d4c9 | d413f3f00dd312697808238df2145b3c5ad06da2 |

The May intermediate files are immutable but are not the June transform. The May lemma
list preserves forms such as `allerdings` or `heute`; June has inflated and
linguistically different stem-like keys `allerding` or `heut`. The current
approved June file contains only lowercase raw-attested spelling keys; some
plausible mechanical form clusters conserve counts exactly, but this neither proves
which rule produced them nor provides a valid linguistic lemma analysis. The
contemporaneous 10:46 message on June 15 uses the exact leading June IPM as a
formatting example; that is confirmation it already existed, not producer source.

No code creating this exact approved file, producer token assignment, transformation
exceptions, POS ledger, or denominator and completeness manifest was recovered.
Do not infer a cutoff, absence, corpus count transfer or canonical lexeme IPM from these
diagnostics. The no-write compiler is for provenance only.

## Replay

Download the original May files from their cited commit and original paths:

- https://raw.githubusercontent.com/landquart/interal/f225974deda3d5d5016615418ed7f373c9dbb1fc/associativvordes/deu_rank_word_ipm.json
- https://raw.githubusercontent.com/landquart/interal/0ae5fa5e9bf7a2aca069146b14f732038397839b/associativvordes/deu_lemma_rank_word_ipm.json

Save as `may-wordform.json` and `may-lemma.json`. All replay inputs are SHA pinned.
`archival.py BUNDLE LEIPZIG_APPROVED_ORIGINAL JUNE_APPROVED_FILE` regenerates
`historical-proof.json`. `replay.py LEIPZIG_APPROVED_ORIGINAL JUNE_APPROVED_FILE
GERMAN_SPACY_LOOKUP_GZ` regenerates `lookup-contrast.json`. The lookup and compact
official Snowball package are used as *negative controls*, never as replacement data.
