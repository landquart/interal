# D238 Russian HeRMIT high-impact native source audit

Read-only on the receipt-pinned D238 SQLite. Active incidence is exact membership
and binding ID, not spelling similarity. No accepted D179/D180/D187/D189 pair
is replayed. The maximum possible effect on currently open recorded decisions is
computed from the incumbent floors and the other categories' unchanged upper bounds.
The artificial zero used in the sensitivity column is never assigned to a source.

Use the existing pinned historical Pymorphy3 2.0.6/OpenCorpora
2.4.417150.4580142 assets. The previous historical full replay reproduces 496,964
of 496,976 approved profile values; its 12 deviations are not treated as exact
source completeness. Select only independently known exact lexical heads with
positive original dictionary-form tokens and complete covered attested paradigms.
Count every native token in each broad envelope (not merely POS winners), padding
with the same approved-data envelope plus an outward per-form rounding cushion.
These are advisory lexical envelopes, not lexical/sense frequency points or
a proof of the complete lexical inventory.

```sh
curl -fL 'https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/ru/ru_full.txt' -o ru_full.txt
PYTHONDONTWRITEBYTECODE=1 python replay.py . /path/to/D238.sqlite ru_full.txt > proof.json
```

Only `текстовой` qualifies in the 22 exact currently unresolved priority heads
checked in one native pass, and the new upper is still above `текстовый`'s
documented floor; the model cannot be newly certified. No database or ranking writes.
