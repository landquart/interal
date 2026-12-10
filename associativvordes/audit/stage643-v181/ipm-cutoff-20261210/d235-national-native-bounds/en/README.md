# EN positive native BNC lexical envelopes

Given the repository checkout as current directory (with its historical replay inputs) and the immutable D234 artifact:

```sh
PYTHONHASHSEED=11 python path/to/replay.py . /path/to/D234.sqlite > regenerated.json
cmp regenerated.json path/to/proof.json
```

Reopens the authenticated complete BNC legacy original *document* wordform ledger,
approved BNC frequency list, historical lookup and complete frozen English dictionary.
One pass per source for the whole candidate set. Casefold and conservatively remove
hyphen separators in the match key. The original complete addressable token counts,
locked lookup-linked contributions and the full approved output are independently
scanned. A stem covers the exact native head, documented inflections and attested
orthographic variants; broader matches are retained, never subtracted. Cases with
no positive literal evidence, missing dictionary head or forms outside the enclosure
are retained as holds. These are deliberately conservative bounds: approved-list
matches are added to source-native tokens rather than assuming exact overlap.
No homograph split, typed point IPM, semantic inference, membership, winner,
production change or publication is claimed. Existing category weights and other
category intervals are preserved verbatim. Each selected pair had a null BNC
upper bound in D234; pair overlap with D226/D233 is a hard replay error. D232
contains external comparator adjustments; these rows never modify that ledger.
